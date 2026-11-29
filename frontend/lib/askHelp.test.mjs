// Run: node --test frontend/lib/askHelp.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { helpLink, helperFromSearch, mailtoHref, smsHref, withoutHelperParam } from "./askHelp.ts";

const read = (name) => JSON.parse(readFileSync(new URL(`../messages/${name}.json`, import.meta.url), "utf8"));

test("the help link is the home page with helper mode on, whatever page it was made on", () => {
  assert.equal(helpLink("https://billback-ten.vercel.app"), "https://billback-ten.vercel.app/?helper=1");
  assert.equal(helpLink("http://localhost:3456"), "http://localhost:3456/?helper=1");
});

test("?helper=1 turns helper mode on; anything else doesn't", () => {
  assert.equal(helperFromSearch("?helper=1"), true);
  assert.equal(helperFromSearch("?x=2&helper=1"), true);
  assert.equal(helperFromSearch(""), false);
  assert.equal(helperFromSearch("?helper=0"), false);
  assert.equal(helperFromSearch("?helper=true"), false);
});

test("text and email links carry the message, encoded", () => {
  const body = "Can you help me? https://billback-ten.vercel.app/?helper=1";
  assert.equal(smsHref(body), "sms:?&body=" + encodeURIComponent(body));
  assert.ok(!smsHref(body).includes(" "));
  const mail = mailtoHref("Help & thanks", body);
  assert.ok(mail.startsWith("mailto:?subject=Help%20%26%20thanks&body="));
  assert.ok(decodeURIComponent(mail).endsWith(body));
});

test("the message exists in English and Spanish, includes the link, and asks for nothing private", () => {
  for (const [name, catalog] of [["en", read("en")], ["es", read("es")]]) {
    const msg = catalog["askhelp.message"];
    assert.ok(msg.includes("{link}"), `${name} message has no {link}`);
    assert.ok(!/\$|\d{3}/.test(msg.replace("{link}", "")), `${name} message should carry no amounts or numbers`);
    assert.ok(catalog["askhelp.button"] && catalog["askhelp.email_subject"], `${name} strings missing`);
  }
});

test("the built message carries the link once and has no other blank to fill in", () => {
  const link = helpLink("https://billback-ten.vercel.app");
  for (const name of ["en", "es"]) {
    const catalog = read(name);
    const template = catalog["askhelp.message"];
    assert.deepEqual(template.match(/\{\w+\}/g), ["{link}"], `${name}: {link} is the only placeholder`);
    const message = template.replace("{link}", link);
    assert.equal(message.split(link).length, 2, `${name}: the link appears once`);
    assert.ok(!/[{}]/.test(message), `${name}: nothing left unfilled`);
    assert.deepEqual(catalog["askhelp.email_subject"].match(/\{\w+\}/g), null, `${name}: the subject has no placeholder`);
    // Encoded for sms: and mailto:, the message survives a round trip, accents and "?" included.
    const sms = smsHref(message);
    assert.ok(/^sms:\?&body=[A-Za-z0-9%._~!*'()-]+$/.test(sms), `${name}: sms link is fully encoded`);
    assert.equal(decodeURIComponent(sms.slice("sms:?&body=".length)), message);
    const mail = mailtoHref(catalog["askhelp.email_subject"], message);
    const query = new URLSearchParams(mail.slice("mailto:?".length).replaceAll("+", "%2B"));
    assert.equal(query.get("subject"), catalog["askhelp.email_subject"]);
    assert.equal(query.get("body"), message);
  }
});

test("the help-link parameter comes out of the address; everything else stays", () => {
  assert.equal(withoutHelperParam("https://billback-ten.vercel.app/?helper=1"), "/");
  assert.equal(withoutHelperParam("http://localhost:3002/?simulate=ai_down&helper=1#how"), "/?simulate=ai_down#how");
  assert.equal(withoutHelperParam("http://localhost:3002/navigators?helper=1&x=2"), "/navigators?x=2");
  assert.equal(withoutHelperParam("http://localhost:3002/?x=2"), "/?x=2");
});
