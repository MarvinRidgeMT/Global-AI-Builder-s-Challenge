"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { AnimatePresence, MotionConfig } from "motion/react";
import { CharityMap } from "@/components/CharityMap";
import { DevPanel } from "@/components/DevPanel";
import { Footer } from "@/components/Footer";
import { HowItWorks } from "@/components/HowItWorks";
import { helperFromSearch, withoutHelperParam } from "@/lib/askHelp";
import { Nav } from "@/components/Nav";
import { TranslationNotice } from "@/components/TranslationNotice";
import { Hero } from "@/components/hero/Hero";
import { Sky } from "@/components/hero/Sky";
import { Button } from "@/components/ui/button";
import { StatusBanner } from "@/components/ui/StatusBanner";
import { AccessibilityProvider } from "@/lib/accessibility";
import type { BatchRow } from "@/lib/batch";
import { checkEligibility, manualPolicy, readBill, readEob, readPolicyFile, readPolicyUrl, estimatePolicy } from "@/lib/api";
import type { LiveAction } from "@/lib/errors";
import { useLiveMode } from "@/lib/hospitals";
import { HelperVoice, I18nProvider, useI18n, type MessageKey } from "@/lib/i18n";
import { MOCK_BILL_READ, MOCK_EOB_READ } from "@/lib/mock";
import { useParallax, useReducedMotionPref } from "@/lib/motion";
import type { NavigatorCase } from "@/lib/navigator";
import {
  FIELD_NAMES,
  type BillReadData,
  type ConfirmedBill,
  type EligibilityData,
  type EligibilityRequest,
  type EobDocument,
  type EobReadData,
  type FieldName,
  type Hospital,
  type ManualInitial,
  type PolicyReadData,
} from "@/lib/types";
import { setCmsPick } from "@/lib/cmsPick";
import { nextNotListedDraft } from "@/lib/notListedDraft";
import { stateFromAddress } from "@/lib/validation";
import type { Benefits } from "./BenefitsQuestion";
import { BatchStep } from "./BatchStep";
import { SimulationNotice } from "./DemoTools";
import { LivePolicyStep } from "./LivePolicyStep";
import { ManualEntry } from "./ManualEntry";
import { emptyDraft, NotListed, type NotListedDraft, type NotListedFocus, type PolicyInput } from "./NotListed";
import { EMPTY_DRAFT, QuestionsStep, type Answers, type AnswersDraft } from "./QuestionsStep";
import { InsuranceStep } from "./InsuranceStep";
import { ReadingStep } from "./ReadingStep";
import type { InjectionFlag } from "./EvidenceMap";
import { ResultStep } from "./ResultStep";
import type { Entrance } from "./StepCard";
import { UploadStep } from "./UploadStep";
import { useBatch } from "./useBatch";

/** The URL doesn't change while the app runs, so there is nothing to subscribe to. */
const noSubscribe = () => () => {};

type Step = "hero" | "upload" | "batch" | "reading" | "insurance" | "manual" | "notListed" | "livePolicy" | "questions" | "result";

interface Reading {
  attempt: number;
  /** Kept in memory only, so "Try again" can resend them and "Add page 1" can read them with the new page.
   *  Empty for the sample reading. */
  files: File[];
  eobFile: File | null;
  promise: Promise<BillReadData>;
  eobPromise: Promise<EobReadData> | null;
  sample: boolean;
  sampleInsurance: boolean;
}

interface Checking {
  attempt: number;
  request: EligibilityRequest;
  household: number;
  benefits: Benefits;
  promise: Promise<EligibilityData>;
}

interface PolicyJob {
  attempt: number;
  /** Kept in memory only, so "Try again" can resend it. */
  input: PolicyInput;
  promise: Promise<PolicyReadData>;
}

const EMPTY_FIELDS = Object.fromEntries(FIELD_NAMES.map((n) => [n, ""])) as Record<FieldName, string>;

function readPolicy(input: PolicyInput): Promise<PolicyReadData> {
  if (input.kind === "url") return readPolicyUrl(input.url);
  if (input.kind === "file") return readPolicyFile(input.file);
  if (input.kind === "estimate") return estimatePolicy(input.body);
  return manualPolicy(input.body);
}

/** A rejection is handled by the step that shows it. This stops it being reported as unhandled if the patient leaves first. */
function quiet<T>(promise: Promise<T>): Promise<T> {
  promise.catch(() => {});
  return promise;
}

/**
 * The whole app as one state machine:
 * hero -> upload -> reading (or manual) -> [not listed -> live policy] -> questions -> result.
 * Everything lives in React state. Nothing is stored, so a refresh starts over.
 */
function FlowInner() {
  const { lang, t } = useI18n();
  const reduce = useReducedMotionPref();
  const parallax = useParallax(!reduce);

  const [step, setStep] = useState<Step>("hero");
  const [entrance, setEntrance] = useState<Entrance>("hero");
  const [reading, setReading] = useState<Reading | null>(null);
  const [bill, setBill] = useState<ConfirmedBill | null>(null);
  const [eob, setEob] = useState<EobDocument | null>(null);
  const [checking, setChecking] = useState<Checking | null>(null);
  // The manual form's starting point when the patient leaves a reading (everything read so far).
  const [manualInitial, setManualInitial] = useState<ManualInitial | null>(null);
  // Bill fields confirmed while the hospital still needs a policy (the "not listed" path).
  const [pendingFields, setPendingFields] = useState<Record<FieldName, string> | null>(null);
  const [notListedDraft, setNotListedDraft] = useState<NotListedDraft>(() => emptyDraft("", null));
  const [notListedFocus, setNotListedFocus] = useState<NotListedFocus>(null);
  const [policyJob, setPolicyJob] = useState<PolicyJob | null>(null);
  const [policyInjection, setPolicyInjection] = useState<InjectionFlag | null>(null);
  const [answers, setAnswers] = useState<AnswersDraft>(EMPTY_DRAFT);
  const [billFromPolicy, setBillFromPolicy] = useState(false);
  const liveMode = useLiveMode();
  // A help link (?helper=1, from "Ask someone to help me") opens the app with helper mode on. Read through
  // useSyncExternalStore so the server's page (no URL) and the browser's first render still match.
  const fromHelpLink = useSyncExternalStore(noSubscribe, () => helperFromSearch(window.location.search), () => false);
  const [navigatorToggle, setNavigatorMode] = useState<boolean | null>(null);
  const navigatorMode = navigatorToggle ?? fromHelpLink;
  // Opened from a help link: turn the toggle on as a click would (set while rendering, so there is no second pass
  // through an effect), then take ?helper=1 out of the address bar, so a refresh doesn't force helper mode on again.
  if (fromHelpLink && navigatorToggle === null) setNavigatorMode(true);
  useEffect(() => {
    if (fromHelpLink) window.history.replaceState(null, "", withoutHelperParam(window.location.href));
  }, [fromHelpLink]);
  const [navigatorCases, setNavigatorCases] = useState<NavigatorCase[]>([]);
  const activeCase = useRef<string | null>(null);
  const caseCount = useRef(0);
  const attempts = useRef(0);
  const visited = useRef(false);
  const batch = useBatch();

  const go = useCallback((next: Step) => {
    setStep((current) => {
      setEntrance(current === "hero" ? "hero" : "step");
      return next;
    });
  }, []);

  const ensureNavigatorCase = useCallback(() => {
    if (!navigatorMode || activeCase.current) return;
    caseCount.current += 1;
    const id = `case-${caseCount.current}`;
    activeCase.current = id;
    setNavigatorCases((items) => [...items, {
      id,
      label: t("navigator.case_label", { n: caseCount.current }),
      status: "started",
      packet: null,
      hospital: "",
      result: "",
    }]);
  }, [navigatorMode, t]);

  // Each new step starts at the top of the page. Back on the hero, focus returns to the CTA.
  useEffect(() => {
    if (!visited.current && step === "hero") return;
    window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    if (!visited.current) {
      visited.current = true;
      return;
    }
    if (step !== "hero") return;
    const timer = window.setTimeout(() => document.getElementById("hero-cta")?.focus(), reduce ? 0 : 400);
    return () => window.clearTimeout(timer);
  }, [step, reduce]);

  useEffect(() => {
    // The batch table isn't one case: each of its bills gets its own (addBatchCases).
    if (navigatorMode && step !== "hero" && step !== "batch") ensureNavigatorCase();
  }, [ensureNavigatorCase, navigatorMode, step]);

  const startReadingPages = useCallback(
    (files: File[], eobFile: File | null = null) => {
      ensureNavigatorCase();
      attempts.current += 1;
      setReading({
        attempt: attempts.current,
        files,
        eobFile,
        sample: files.length === 0,
        sampleInsurance: false,
        promise: quiet(files.length ? readBill(files) : Promise.resolve(MOCK_BILL_READ)),
        eobPromise: eobFile ? quiet(readEob(eobFile)) : null,
      });
      go("reading");
    },
    [ensureNavigatorCase, go],
  );

  const startReading = useCallback(
    (file: File | null, eobFile: File | null = null) => startReadingPages(file ? [file] : [], eobFile),
    [startReadingPages],
  );

  const startSampleInsurance = useCallback(() => {
    ensureNavigatorCase();
    attempts.current += 1;
    setReading({
      attempt: attempts.current,
      files: [],
      eobFile: null,
      sample: true,
      sampleInsurance: true,
      promise: Promise.resolve(MOCK_BILL_READ),
      eobPromise: Promise.resolve(MOCK_EOB_READ),
    });
    go("reading");
  }, [ensureNavigatorCase, go]);

  const startChecking = useCallback(
    (request: EligibilityRequest, benefits: Benefits = "skip") => {
      attempts.current += 1;
      setChecking({
        attempt: attempts.current,
        request,
        household: request.household_size,
        benefits,
        promise: quiet(checkEligibility(request)),
      });
      go("result");
    },
    [go],
  );

  const onConfirm = useCallback(
    (confirmed: ConfirmedBill) => {
      setBill(confirmed);
      setBillFromPolicy(false);
      go(reading?.eobPromise ? "insurance" : "questions");
    },
    [go, reading],
  );

  const openManual = useCallback(
    (initial: ManualInitial | null) => {
      setManualInitial(initial);
      go("manual");
    },
    [go],
  );

  const onNotListed = useCallback(
    (fields: Record<FieldName, string>) => {
      // A different hospital's bill starts a fresh draft, so the old hospital never reaches the policy check.
      setNotListedDraft((d) => nextNotListedDraft(d, pendingFields, fields, stateFromAddress(fields.hospital_address)));
      setPendingFields(fields);
      setNotListedFocus(null);
      go("notListed");
    },
    [go, pendingFields],
  );

  const startPolicy = useCallback(
    (input: PolicyInput, draft: NotListedDraft) => {
      attempts.current += 1;
      setNotListedDraft(draft);
      setPolicyJob({ attempt: attempts.current, input, promise: quiet(readPolicy(input)) });
      go("livePolicy");
    },
    [go],
  );

  const onLiveAction = useCallback(
    (action: LiveAction) => {
      if (action === "retry" && policyJob) {
        startPolicy(policyJob.input, notListedDraft);
        return;
      }
      setNotListedFocus(action === "manual" ? "manual" : "upload");
      go("notListed");
    },
    [go, policyJob, notListedDraft, startPolicy],
  );

  const onPolicyReady = useCallback(
    (hospital: Hospital) => {
      setBill({ fields: pendingFields ?? EMPTY_FIELDS, hospital });
      setBillFromPolicy(true);
      // S1: the policy we just read may carry text aimed at the AI; the evidence map warns about it on the result.
      policyJob?.promise.then(
        (data) => setPolicyInjection(data.injection ?? null),
        () => setPolicyInjection(null),
      );
      go("questions");
    },
    [go, pendingFields, policyJob],
  );

  const confirmInsurance = useCallback((confirmed: EobDocument) => {
    setEob(confirmed);
    go("questions");
  }, [go]);

  const skipInsurance = useCallback(() => {
    setEob(null);
    go("questions");
  }, [go]);

  const retryInsurance = useCallback(() => {
    if (!reading?.eobFile) {
      skipInsurance();
      return;
    }
    attempts.current += 1;
    setReading((current) => current ? {
      ...current,
      attempt: attempts.current,
      eobPromise: quiet(readEob(current.eobFile as File)),
    } : current);
  }, [reading, skipInsurance]);

  const onAnswers = useCallback(
    ({ household, income, benefits }: Answers, draft: AnswersDraft) => {
      setAnswers(draft);
      if (!bill) return;
      startChecking({
        hospital_slug: bill.hospital.slug,
        household_size: household,
        annual_income: income,
        state: bill.hospital.state,
      }, benefits);
    },
    [bill, startChecking],
  );

  // Back from the questions: to the policy we read, or to the bill details with everything kept.
  const onQuestionsBack = useCallback(
    (draft: AnswersDraft) => {
      setAnswers(draft);
      if (billFromPolicy && policyJob) {
        go("livePolicy");
        return;
      }
      openManual(bill ? { fields: bill.fields, lowConfidence: [], hospital: bill.hospital } : null);
    },
    [billFromPolicy, policyJob, bill, go, openManual],
  );

  const startOver = useCallback(() => {
    setReading(null);
    setBill(null);
    setEob(null);
    setChecking(null);
    setManualInitial(null);
    setPendingFields(null);
    setNotListedDraft(emptyDraft("", null));
    setCmsPick(null);
    setNotListedFocus(null);
    setPolicyJob(null);
    setPolicyInjection(null);
    setAnswers(EMPTY_DRAFT);
    setBillFromPolicy(false);
    activeCase.current = null;
    go("hero");
  }, [go]);

  const navigatorResult = useCallback((data: EligibilityData) => {
    const id = activeCase.current;
    if (!navigatorMode || !id || !bill || !checking) return;
    const titleKey = `result.title.${data.status}` as MessageKey;
    setNavigatorCases((items) => items.map((item) => item.id === id ? {
      ...item,
      status: "result",
      hospital: data.hospital_name || bill.hospital.name,
      result: t(titleKey),
      packet: {
        bill: bill.fields,
        hospital_slug: bill.hospital.slug,
        household_size: checking.household,
        annual_income: checking.request.annual_income,
        eligibility: {
          status: data.status,
          percent_of_fpl: data.percent_of_fpl,
          quote: data.evidence.quote,
          page: data.evidence.page,
          fpl_year: data.fpl_year ?? null,
        },
        lang: lang === "es" ? "es" : "en",
        benefits: checking.benefits === "yes",
      },
    } : item));
  }, [bill, checking, lang, navigatorMode, t]);

  const navigatorPacketDownloaded = useCallback(() => {
    const id = activeCase.current;
    if (!id) return;
    setNavigatorCases((items) => items.map((item) => item.id === id ? { ...item, status: "packet_downloaded" } : item));
  }, []);

  /** One navigator case per batch bill, labelled with its file name. Returns the new case ids in order. */
  const addBatchCases = useCallback((fileNames: string[]) => {
    const ids = fileNames.map(() => {
      caseCount.current += 1;
      return `case-${caseCount.current}`;
    });
    const first = caseCount.current - fileNames.length + 1;
    setNavigatorCases((items) => [...items, ...fileNames.map((name, i) => ({
      id: ids[i],
      label: `${t("navigator.case_label", { n: first + i })} · ${name}`,
      status: "started" as const,
      packet: null,
      hospital: "",
      result: "",
    }))]);
    return ids;
  }, [t]);

  const openBatch = useCallback(() => {
    // Leaving a case nothing was done for yet (e.g. the upload screen) drops it, so it isn't left as "Started".
    const id = activeCase.current;
    activeCase.current = null;
    if (id && !batch.rows.some((row) => row.caseId === id)) {
      setNavigatorCases((items) => items.filter((item) => item.id !== id || item.status !== "started" || item.packet));
      if (id === `case-${caseCount.current}` && !navigatorCases.some((c) => c.id === id && c.status !== "started")) {
        caseCount.current -= 1;
      }
    }
    go("batch");
  }, [batch.rows, go, navigatorCases]);

  /** "Review" on a batch row: the normal confirm flow for that bill, tracked as that row's case. */
  const reviewBatchRow = useCallback((row: BatchRow) => {
    activeCase.current = row.caseId;
    if (!row.read) {
      openManual(null);
      return;
    }
    attempts.current += 1;
    setReading({
      attempt: attempts.current,
      files: [row.file],
      eobFile: null,
      sample: false,
      sampleInsurance: false,
      promise: Promise.resolve(row.read),
      eobPromise: null,
    });
    go("reading");
  }, [go, openManual]);

  const navigatorAllDownloaded = useCallback((ids: string[]) => {
    const downloaded = new Set(ids);
    setNavigatorCases((items) => items.map((item) => downloaded.has(item.id) ? { ...item, status: "packet_downloaded" } : item));
  }, []);

  return (
    <MotionConfig reducedMotion="user">
      <div className={step === "hero" ? "stage" : "stage in-step"}>
        <Sky parallax={parallax} />
        <Nav navigatorMode={navigatorMode} onNavigatorMode={(value) => {
          setNavigatorMode(value);
        }} />
        <TranslationNotice />
        <SimulationNotice />
        {navigatorMode && (
          <div className="navigator-notice">
            <StatusBanner variant="info" title={t("navigator.active_title")}>
              <p>{t("navigator.active_note")}</p>
            </StatusBanner>
          </div>
        )}
        {batch.rows.length > 0 && step !== "batch" && (
          <div className="batch-return">
            <Button variant="ghost" onClick={openBatch}>{t("batch.return", { n: batch.rows.length })}</Button>
          </div>
        )}
        <HelperVoice on={navigatorMode}>
        <main>
          <AnimatePresence mode="wait">
            {step === "hero" && (
              <Hero
                key={reduce ? "hero-still" : "hero"}
                onStart={() => {
                  ensureNavigatorCase();
                  go("upload");
                }}
                parallax={parallax}
                reduce={reduce}
              />
            )}
            {step === "upload" && (
              <UploadStep
                key="upload"
                entrance={entrance}
                reduce={reduce}
                onFile={startReading}
                onSampleInsurance={startSampleInsurance}
                onManual={() => {
                  ensureNavigatorCase();
                  openManual(null);
                }}
                navigator={navigatorMode}
                onBatch={navigatorMode ? openBatch : undefined}
              />
            )}
            {step === "batch" && (
              <BatchStep
                key="batch"
                entrance={entrance}
                reduce={reduce}
                rows={batch.rows}
                counts={batch.counts}
                leftOut={batch.leftOut}
                paused={batch.paused}
                running={batch.running}
                cases={navigatorCases}
                onFiles={(files) => batch.start(files, addBatchCases)}
                onReview={reviewBatchRow}
                onRetry={batch.retry}
                onClear={batch.clear}
                onBack={() => go("upload")}
                onDownloaded={navigatorAllDownloaded}
              />
            )}
            {step === "insurance" && reading?.eobPromise && (
              <InsuranceStep
                key={`insurance-${reading.attempt}`}
                entrance={entrance}
                reduce={reduce}
                reading={reading.eobPromise}
                sample={reading.sampleInsurance}
                onConfirm={confirmInsurance}
                onRetry={retryInsurance}
                onSkip={skipInsurance}
              />
            )}
            {step === "reading" && reading && (
              <ReadingStep
                key={`reading-${reading.attempt}`}
                entrance={entrance}
                reduce={reduce}
                reading={reading.promise}
                sample={reading.sample}
                onConfirm={onConfirm}
                onNotListed={onNotListed}
                onRetry={() => (reading.files.length ? startReadingPages(reading.files, reading.eobFile) : go("upload"))}
                onAddPages={(more) => startReadingPages([...reading.files, ...more], reading.eobFile)}
                onRetake={() => go("upload")}
                onManual={(initial) => {
                  ensureNavigatorCase();
                  openManual(initial ?? null);
                }}
                onSample={() => startReading(null)}
              />
            )}
            {step === "manual" && (
              <ManualEntry
                key="manual"
                entrance={entrance}
                reduce={reduce}
                initial={manualInitial}
                onConfirm={onConfirm}
                onNotListed={onNotListed}
                onBack={() => go("upload")}
              />
            )}
            {step === "notListed" && (
              <NotListed
                key={`not-listed-${notListedFocus ?? "top"}`}
                entrance={entrance}
                reduce={reduce}
                liveMode={liveMode}
                draft={notListedDraft}
                focus={notListedFocus}
                onRead={startPolicy}
                onBack={() =>
                  openManual(pendingFields ? { fields: pendingFields, lowConfidence: [], hospital: null } : null)
                }
              />
            )}
            {step === "livePolicy" && policyJob && (
              <LivePolicyStep
                key={`live-${policyJob.attempt}`}
                entrance={entrance}
                reduce={reduce}
                reading={policyJob.promise}
                kind={policyJob.input.kind}
                policyUrl={policyJob.input.kind === "url" ? policyJob.input.url : null}
                fallbackName={notListedDraft.hospital || pendingFields?.hospital_name || ""}
                fallbackState={notListedDraft.state || stateFromAddress(pendingFields?.hospital_address)}
                onContinue={onPolicyReady}
                onAction={onLiveAction}
                onBack={() => {
                  setNotListedFocus(null);
                  go("notListed");
                }}
              />
            )}
            {step === "questions" && (
              <QuestionsStep
                key="questions"
                entrance={entrance}
                reduce={reduce}
                initial={answers}
                onSubmit={onAnswers}
                onBack={onQuestionsBack}
                navigator={navigatorMode}
              />
            )}
            {step === "result" && checking && bill && (
              <ResultStep
                key={`result-${checking.attempt}`}
                entrance={entrance}
                reduce={reduce}
                checking={checking.promise}
                bill={bill}
                household={checking.household}
                income={checking.request.annual_income}
                benefits={checking.benefits}
                eob={eob}
                injection={billFromPolicy ? policyInjection : null}
                onRetry={() => startChecking(checking.request, checking.benefits)}
                onEditAnswers={() => go("questions")}
                onStartOver={startOver}
                navigator={navigatorMode}
                navigatorCases={navigatorCases}
                onResult={navigatorResult}
                onPacketDownloaded={navigatorPacketDownloaded}
                onNavigatorDownloaded={navigatorAllDownloaded}
              />
            )}
          </AnimatePresence>
        </main>
        </HelperVoice>
      </div>
      <HowItWorks askHelp={!navigatorMode} />
      <CharityMap
        onCheckBill={() => {
          if (step !== "hero") return;
          ensureNavigatorCase();
          go("upload");
        }}
      />
      <Footer />
      <DevPanel />
    </MotionConfig>
  );
}

export function Flow() {
  return (
    <I18nProvider>
      <AccessibilityProvider>
        <FlowInner />
      </AccessibilityProvider>
    </I18nProvider>
  );
}
