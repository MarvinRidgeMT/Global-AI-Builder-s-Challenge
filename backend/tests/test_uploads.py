"""S5 upload hardening: type from bytes, metadata never reaches the model, bombs and risky PDFs refused."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import ExifTags, Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, DictionaryObject, NameObject, TextStringObject

from backend.app import app
from backend.bill_reader import image_prep
from backend.bill_reader import reader as bill_reader
from backend.policy_reader.llm_clients import ModelResult, PromptInput
from backend.security import uploads
from backend.tests.pdf_factory import make_pdf

REPO = Path(__file__).resolve().parents[2]
SHARP = REPO / "sample_bills" / "bill_01_clean.jpg"
client = TestClient(app)

CAMERA_MAKE = "FictionalCam"
CAMERA_MODEL = "Model Z-9 Testing"
GPS_LAT = (40.0, 26.0, 46.15)  # a made-up location


class RecordingClient:
    """Fake model client that keeps every prompt it was sent."""

    def __init__(self) -> None:
        self.prompts: list[PromptInput] = []

    def generate(self, prompt: PromptInput) -> ModelResult:
        self.prompts.append(prompt)
        fields = {k: {"value": "x", "confidence": 0.95, "note": ""} for k in
                  ("hospital_name", "hospital_address", "amount_due", "service_date", "account_number")}
        return ModelResult(text=json.dumps(fields), input_tokens=1, output_tokens=1, seconds=0.0, model="fake")


@pytest.fixture(scope="module")
def gps_photo() -> bytes:
    """A real bill photo re-saved with camera + GPS EXIF, an ICC profile, XMP and a comment."""
    img = Image.open(SHARP).convert("RGB")
    exif = Image.Exif()
    exif[ExifTags.Base.Make] = CAMERA_MAKE
    exif[ExifTags.Base.Model] = CAMERA_MODEL
    exif[ExifTags.Base.DateTimeOriginal] = "2026:11:20 09:41:00"
    exif[ExifTags.Base.Orientation] = 6  # rotated: the reader must still apply it
    gps = exif.get_ifd(ExifTags.IFD.GPSInfo)
    gps[ExifTags.GPS.GPSLatitudeRef] = "N"
    gps[ExifTags.GPS.GPSLatitude] = GPS_LAT
    gps[ExifTags.GPS.GPSLongitudeRef] = "W"
    gps[ExifTags.GPS.GPSLongitude] = (79.0, 58.0, 56.0)
    out = io.BytesIO()
    img.save(out, format="JPEG", exif=exif, icc_profile=b"fake-icc-profile-bytes" * 4,
             xmp=b"<x:xmpmeta>FictionalCam xmp</x:xmpmeta>", comment=b"taken by FictionalCam")
    data = out.getvalue()
    assert Image.open(io.BytesIO(data)).getexif().get_ifd(ExifTags.IFD.GPSInfo)  # the fixture really has GPS
    return data


# ---------- magic bytes ----------

@pytest.mark.parametrize("fmt,kind", [("JPEG", "jpeg"), ("PNG", "png"), ("WEBP", "webp")])
def test_image_types_are_sniffed_from_bytes(fmt, kind):
    out = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(out, format=fmt)
    assert uploads.sniff(out.getvalue()) == kind


def test_heic_brand_is_recognized_and_avif_is_not():
    assert uploads.sniff(b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic") == "heif"
    assert uploads.sniff(b"\x00\x00\x00\x1cftypavif\x00\x00\x00\x00avifmif1") is None


def test_pdf_and_unknown_bytes():
    assert uploads.sniff(make_pdf(["x"])) == "pdf"
    assert uploads.sniff(b"GIF89a....") is None
    assert uploads.sniff(b"<html><script>") is None


def test_a_pdf_labelled_as_jpeg_is_read_as_a_pdf_not_an_image():
    """The browser's Content-Type is ignored: the bytes decide."""
    pdf = make_pdf(["Hospital statement " * 10])
    rec = RecordingClient()
    bill_reader.read_bill(pdf, "image/jpeg", client=rec)
    assert rec.prompts[0].images == () and "BILL TEXT" in rec.prompts[0].policy_text


def test_a_photo_labelled_as_pdf_is_read_as_a_photo():
    rec = RecordingClient()
    bill_reader.read_bill(SHARP.read_bytes(), "application/pdf", client=rec)
    assert len(rec.prompts[0].images) == 1


def test_api_refuses_html_disguised_as_a_photo():
    resp = client.post("/api/bill/read", files={"file": ("bill.jpg", b"<html><body>hi</body></html>", "image/jpeg")})
    assert resp.status_code == 400 and resp.json()["code"] == "bad_file"


def test_api_refuses_a_policy_upload_that_is_not_a_pdf():
    resp = client.post("/api/policy/read", files={"file": ("policy.pdf", b"PK\x03\x04zip", "application/pdf")})
    assert resp.status_code == 400 and resp.json()["code"] == "bad_file"


# ---------- metadata ----------

def test_photo_sent_to_the_model_has_no_exif_gps_icc_xmp_or_comment(gps_photo):
    rec = RecordingClient()
    bill_reader.read_bill(gps_photo, "image/jpeg", client=rec)
    sent = rec.prompts[0].images[0].data
    img = Image.open(io.BytesIO(sent))
    assert len(img.getexif()) == 0
    assert not img.getexif().get_ifd(ExifTags.IFD.GPSInfo)
    assert not {"exif", "icc_profile", "xmp", "comment"} & set(img.info)
    for marker in (b"Exif", CAMERA_MAKE.encode(), CAMERA_MODEL.encode(), b"fake-icc", b"xmpmeta", b"2026:11:20"):
        assert marker not in sent, marker


def test_orientation_is_applied_before_the_exif_is_dropped(gps_photo):
    """Orientation 6 = rotate 90 degrees. The fixture tags an upright photo, so after the EXIF turn its text is
    sideways; the week-2 orientation check then turns it back (90 or 270). That turn only happens if the EXIF rotation
    was applied first, and the model gets upright text either way."""
    from backend.bill_reader.orientation import detect_rotation

    original = Image.open(SHARP)
    part, rotation = image_prep.prepare_upright(gps_photo)
    out = Image.open(io.BytesIO(part.data))
    assert rotation.degrees in (90, 270)
    assert (out.width > out.height) == (original.width > original.height)
    assert detect_rotation(out).degrees == 0


def test_bill_pdf_sent_raw_to_the_model_has_no_document_metadata():
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(make_pdf(["", ""]))))  # scanned-like: no text layer, so it's sent raw
    writer.add_metadata({"/Author": "Rosalind Q. Testperson", "/Creator": "FictionalCam Scanner"})
    out = io.BytesIO()
    writer.write(out)
    rec = RecordingClient()
    bill_reader.read_bill(out.getvalue(), "application/pdf", client=rec)
    sent = rec.prompts[0].pdf_bytes
    assert sent and PdfReader(io.BytesIO(sent)).metadata is None
    assert b"Testperson" not in sent and b"FictionalCam" not in sent


# ---------- decompression bombs ----------

def test_max_image_pixels_is_set_deliberately():
    assert Image.MAX_IMAGE_PIXELS == image_prep.MAX_IMAGE_PIXELS == 60_000_000


def _png_header_claiming(width: int, height: int) -> bytes:
    """A tiny PNG whose header says it is huge (a decompression bomb is refused from the header alone)."""
    import struct
    import zlib

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(b"\x00" * 64)) + chunk(b"IEND", b"")


@pytest.mark.parametrize("size", [(9000, 7000), (30000, 30000)])  # just over the cap; far over (Pillow's own error)
def test_oversized_image_is_refused_before_decoding(size):
    with pytest.raises(image_prep.ImageError, match="too large"):
        image_prep.prepare_image(_png_header_claiming(*size))


def test_api_answers_a_bomb_with_a_clear_400_not_a_500():
    resp = client.post("/api/bill/read", files={"file": ("bill.png", _png_header_claiming(30000, 30000), "image/png")})
    assert resp.status_code == 400
    assert resp.json()["code"] == "bad_file" and "too large" in resp.json()["error"]


# ---------- PDF page cap, password, scripts, attachments ----------

def _js_pdf() -> bytes:
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(make_pdf(["Statement " * 20]))))
    action = DictionaryObject({NameObject("/S"): NameObject("/JavaScript"), NameObject("/JS"): TextStringObject("1")})
    tree = DictionaryObject({NameObject("/Names"): ArrayObject([TextStringObject("a"), writer._add_object(action)])})
    writer._root_object[NameObject("/Names")] = DictionaryObject({NameObject("/JavaScript"): writer._add_object(tree)})
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def _attachment_pdf() -> bytes:
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(make_pdf(["Financial assistance policy " * 20]))))
    writer.add_attachment("notes.txt", b"hello")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def _locked_pdf() -> bytes:
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(make_pdf(["x"]))))
    writer.encrypt(user_password="secret", owner_password="owner")
    out = io.BytesIO()
    writer.write(out)
    return out.getvalue()


def test_page_cap_is_30_and_31_pages_is_refused():
    assert uploads.MAX_PDF_PAGES == 30
    uploads.check_pdf(make_pdf(["p"] * 30), allow_attachments=False)
    with pytest.raises(uploads.UploadRejected) as err:
        uploads.check_pdf(make_pdf(["p"] * 31), allow_attachments=False)
    assert err.value.code == "too_many_pages"


@pytest.mark.parametrize("route", ["/api/bill/read", "/api/policy/read"])
def test_api_refuses_a_31_page_pdf_everywhere(route):
    resp = client.post(route, files={"file": ("doc.pdf", make_pdf(["page"] * 31), "application/pdf")})
    assert resp.status_code == 413 and resp.json()["code"] == "too_many_pages"


@pytest.mark.parametrize("route", ["/api/bill/read", "/api/policy/read"])
def test_api_refuses_pdfs_with_javascript(route):
    resp = client.post(route, files={"file": ("doc.pdf", _js_pdf(), "application/pdf")})
    assert resp.status_code == 422 and resp.json()["code"] == "pdf_active_content"


@pytest.mark.parametrize("route", ["/api/bill/read", "/api/policy/read"])
def test_api_refuses_password_protected_pdfs(route):
    resp = client.post(route, files={"file": ("doc.pdf", _locked_pdf(), "application/pdf")})
    assert resp.status_code == 422 and resp.json()["code"] == "pdf_encrypted"


def test_attachments_are_refused_on_bills_but_not_on_policies():
    with pytest.raises(uploads.UploadRejected) as err:
        uploads.check_bill_upload(_attachment_pdf())
    assert err.value.code == "pdf_active_content"
    uploads.check_policy_pdf(_attachment_pdf())  # Duke's real policy embeds an Acrobat report


def test_every_curated_policy_passes_the_policy_checks():
    """Includes Baptist Health (owner-password only, opens without one) and Duke (has an attachment)."""
    for path in sorted((REPO / "data" / "policies").glob("*.pdf")):
        uploads.check_policy_pdf(path.read_bytes())


def test_every_sample_bill_passes_the_bill_checks():
    for path in sorted((REPO / "sample_bills").iterdir()):
        if path.suffix.lower() in (".jpg", ".jpeg", ".png", ".pdf"):
            assert uploads.check_bill_upload(path.read_bytes()) in uploads.IMAGE_KINDS | {"pdf"}, path


def test_refusal_messages_never_include_file_contents():
    for data in (_js_pdf(), _locked_pdf(), make_pdf(["SECRET-ACCOUNT-991"] * 31)):
        with pytest.raises(uploads.UploadRejected) as err:
            uploads.check_bill_upload(data)
        assert "SECRET" not in str(err.value) and "Statement" not in str(err.value)


# ---------- insurance statements (EOB reader, from PR #2) ----------

from backend.eob_reader import reader as eob_reader  # noqa: E402
from backend.tests.test_eob_reader import FakeClient as EobFakeClient, payload as eob_payload  # noqa: E402

SAMPLE_EOB = REPO / "frontend" / "public" / "samples" / "eob-clean.pdf"


def test_eob_page_cap_is_the_shared_cap():
    assert eob_reader.MAX_TEXT_PDF_PAGES == uploads.MAX_PDF_PAGES == 30


def test_eob_type_comes_from_bytes_not_content_type():
    fake = EobFakeClient(eob_payload())
    eob_reader.read_eob(SAMPLE_EOB.read_bytes(), "image/png", client=fake)  # a PDF labelled as a photo
    assert fake.prompts[0].images == () and "INSURANCE STATEMENT TEXT" in fake.prompts[0].policy_text
    with pytest.raises(eob_reader.EobReadError) as err:
        eob_reader.read_eob(b"<html>not an eob</html>", "application/pdf", client=EobFakeClient(eob_payload()))
    assert err.value.code == "bad_file"


def test_eob_photo_sent_to_the_model_has_no_exif_gps(gps_photo):
    fake = EobFakeClient(eob_payload())
    eob_reader.read_eob(gps_photo, "image/jpeg", client=fake)
    sent = fake.prompts[0].images[0].data
    assert len(Image.open(io.BytesIO(sent)).getexif()) == 0
    for marker in (b"Exif", CAMERA_MAKE.encode(), b"fake-icc", b"xmpmeta"):
        assert marker not in sent, marker


def test_scanned_eob_pdf_sent_raw_has_no_document_metadata():
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(make_pdf(["", ""]))))
    writer.add_metadata({"/Author": "Rosalind Q. Testperson", "/Subject": "Member ID 99-ABC"})
    out = io.BytesIO()
    writer.write(out)
    fake = EobFakeClient(eob_payload())
    eob_reader.read_eob(out.getvalue(), "application/pdf", client=fake)
    sent = fake.prompts[0].pdf_bytes
    assert sent and PdfReader(io.BytesIO(sent)).metadata is None
    assert b"Testperson" not in sent and b"99-ABC" not in sent


@pytest.mark.parametrize("make,code,status", [
    (lambda: make_pdf(["claim"] * 31), "too_many_pages", 413),
    (_js_pdf, "pdf_active_content", 422),
    (_attachment_pdf, "pdf_active_content", 422),
    (_locked_pdf, "pdf_encrypted", 422),
])
def test_eob_api_refuses_risky_pdfs_with_a_code(make, code, status):
    resp = client.post("/api/eob/read", files={"file": ("eob.pdf", make(), "application/pdf")})
    assert resp.status_code == status and resp.json()["code"] == code


def test_eob_api_refuses_a_bomb_with_a_clear_400():
    resp = client.post("/api/eob/read", files={"file": ("eob.png", _png_header_claiming(30000, 30000), "image/png")})
    assert resp.status_code == 400 and resp.json()["code"] == "bad_file" and "too large" in resp.json()["error"]


def test_every_sample_eob_passes_the_checks():
    for path in sorted((REPO / "frontend" / "public" / "samples").glob("eob-*.pdf")):
        assert uploads.check_patient_upload(path.read_bytes(), what="insurance statement") == "pdf", path
