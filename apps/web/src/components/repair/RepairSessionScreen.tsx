import { useCallback, useEffect, useRef, useState } from "react";
import {
  advanceRepairSession,
  ApiError,
  completeRepairSession,
  getRepairSummary,
  repairTurn,
} from "../../lib/api.ts";
import {
  controlsFor,
  currentStep,
  isTerminal,
  needsExpert,
  progress,
  sessionControls,
} from "../../lib/repair.ts";
import type {
  AgentTurn,
  RepairEventType,
  RepairSession,
  RepairSummary,
} from "../../types/report.ts";
import Button from "../ui/Button.tsx";
import AgentTranscript from "./AgentTranscript.tsx";
import CameraFeed, { type CameraHandle } from "./CameraFeed.tsx";
import CameraModal from "./CameraModal.tsx";
import ExpertHandoff from "./ExpertHandoff.tsx";
import RepairProgress from "./RepairProgress.tsx";
import RepairStepPanel from "./RepairStepPanel.tsx";
import RepairSummaryView from "./RepairSummaryView.tsx";
import SafetyStatusIndicator from "./SafetyStatusIndicator.tsx";
import SessionControls from "./SessionControls.tsx";
import VisionOverlay from "./VisionOverlay.tsx";

/** Speak text if the browser supports it; silently no-op otherwise. */
function speak(text: string): void {
  try {
    const synth = window.speechSynthesis;
    if (!synth || !("SpeechSynthesisUtterance" in window)) return;
    synth.cancel();
    synth.speak(new SpeechSynthesisUtterance(text));
  } catch {
    /* voice is optional — degrade silently */
  }
}

/**
 * The guided-repair screen. Drives the server state machine one step at a time:
 * every transition is a validated `advance` call, and an agent turn only ever
 * narrates / reads a shown frame — the server decides what is allowed. Works
 * fully in scripted mode with no live provider. Voice is best-effort via the
 * free browser Web Speech API and degrades silently.
 */
export default function RepairSessionScreen({
  initialSession,
  onExit,
}: {
  initialSession: RepairSession;
  onExit?: () => void;
}) {
  const [session, setSession] = useState<RepairSession>(initialSession);
  const [turns, setTurns] = useState<AgentTurn[]>([]);
  const [lastVerification, setLastVerification] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [summary, setSummary] = useState<RepairSummary | null>(null);
  const [voiceOn, setVoiceOn] = useState(false);
  // The frozen frame the agent was shown + its read of it (the vision overlay).
  const [capturedFrameUrl, setCapturedFrameUrl] = useState<string | null>(null);
  const [verificationTurn, setVerificationTurn] = useState<AgentTurn | null>(null);
  const [analyzingFrame, setAnalyzingFrame] = useState(false);
  const [cameraOpen, setCameraOpen] = useState(false);
  const cameraRef = useRef<CameraHandle | null>(null);
  const narratedFor = useRef<string>(""); // guard so we narrate each step once

  // Swap a held object URL, revoking the previous one so frames don't leak.
  const setFrame = useCallback((url: string | null) => {
    setCapturedFrameUrl((prev) => {
      if (prev) URL.revokeObjectURL(prev);
      return url;
    });
  }, []);

  const step = currentStep(session);
  const safetyFlag = turns.length > 0 && turns[turns.length - 1].safety_flag;

  const pushTurn = useCallback(
    (turn: AgentTurn) => {
      setTurns((prev) => [...prev, turn]);
      if (turn.verification_status) setLastVerification(turn.verification_status);
      if (voiceOn) speak(turn.message);
    },
    [voiceOn],
  );

  // Fetch a narrating turn when a step becomes active or needs clarifying.
  useEffect(() => {
    const key = `${session.status}:${session.current_step_id ?? ""}`;
    if (
      (session.status === "INSTRUCTION_ACTIVE" ||
        session.status === "CLARIFICATION_REQUIRED") &&
      narratedFor.current !== key
    ) {
      narratedFor.current = key;
      repairTurn(session.id, {})
        .then(pushTurn)
        .catch(() => {
          /* narration is best-effort; the step panel still shows the text */
        });
    }
  }, [session.status, session.current_step_id, session.id, pushTurn]);

  // Fetch the summary once the session reaches a terminal state.
  useEffect(() => {
    if (isTerminal(session.status) && summary === null) {
      getRepairSummary(session.id)
        .then(setSummary)
        .catch(() => {});
    }
  }, [session.status, session.id, summary]);

  const onEvent = useCallback(
    async (event: RepairEventType, capturesFrame: boolean) => {
      setBusy(true);
      setError(null);
      try {
        let frame: Blob | null = null;
        if (capturesFrame && cameraRef.current) {
          frame = await cameraRef.current.capture();
        }
        const next = await advanceRepairSession(session.id, event);
        setSession(next);
        // Entering verification: send the frame for the agent to read. The turn
        // records the agent's read on the server-side step; the server still
        // decides whether VERIFY_CONFIRMED is allowed. We freeze the exact frame
        // and overlay the agent's real read of it (the vision overlay).
        if (next.status === "VISUAL_VERIFICATION") {
          if (frame) setFrame(URL.createObjectURL(frame));
          setVerificationTurn(null);
          setAnalyzingFrame(true);
          try {
            const turn = await repairTurn(next.id, {
              frame,
              userMessage: "Here's the result.",
            });
            pushTurn(turn);
            setVerificationTurn(turn);
          } finally {
            setAnalyzingFrame(false);
          }
        }
      } catch (e) {
        setError(
          e instanceof ApiError
            ? e.status === 409
              ? "That isn't allowed right now — follow the current step."
              : e.message
            : "Something went wrong. Please try again.",
        );
      } finally {
        setBusy(false);
      }
    },
    [session.id, pushTurn, setFrame],
  );

  // Clear the frozen frame once we leave the verification states (next step,
  // retry, or terminal) so the live camera returns and no frame URL leaks.
  useEffect(() => {
    if (
      session.status !== "VISUAL_VERIFICATION" &&
      session.status !== "CLARIFICATION_REQUIRED"
    ) {
      setFrame(null);
      setVerificationTurn(null);
      setAnalyzingFrame(false);
    }
  }, [session.status, setFrame]);

  // Revoke any held frame URL on unmount.
  useEffect(() => () => setFrame(null), [setFrame]);

  // The live camera is needed only while a camera step is active and no frame
  // has been frozen yet. Close the modal GRACEFULLY as soon as that stops being
  // true — i.e. once a frame is captured or the step moves on. We never
  // force-open it here; the user opens it with the "Open camera" button.
  const cameraStepLive =
    (session.status === "DEVICE_IDENTIFICATION" ||
      session.status === "WAITING_FOR_USER" ||
      session.status === "CLARIFICATION_REQUIRED") &&
    capturedFrameUrl === null;
  useEffect(() => {
    if (!cameraStepLive) setCameraOpen(false);
  }, [cameraStepLive]);

  async function reportOutcome(working: boolean) {
    setBusy(true);
    try {
      const s = await completeRepairSession(session.id, working);
      setSummary(s);
      setSession((prev) => ({ ...prev, outcome_reported_by_user: working }));
    } catch {
      setError("Couldn't save your result.");
    } finally {
      setBusy(false);
    }
  }

  const controls = controlsFor(session, lastVerification);
  const secondary = sessionControls(session);
  const terminal = isTerminal(session.status);
  const askOutcome =
    session.status === "COMPLETED" && session.outcome_reported_by_user == null;
  const expert =
    needsExpert(session) || session.outcome_reported_by_user === false;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold">Guided repair</h1>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setVoiceOn((v) => !v)}
            aria-pressed={voiceOn}
            className="rounded-full border border-line px-3 py-1 text-xs font-medium"
          >
            {voiceOn ? "Voice on" : "Voice off"}
          </button>
          {onExit && (
            <Button variant="ghost" onClick={onExit} className="!px-2 !text-xs">
              Exit
            </Button>
          )}
        </div>
      </div>

      <SafetyStatusIndicator
        verdict={session.safety_verdict}
        mode={session.session_mode}
        safetyFlag={safetyFlag}
      />
      <RepairProgress progress={progress(session)} />

      {!terminal && (
        <>
          <RepairStepPanel
            step={step}
            lead={
              session.status === "SAFETY_CHECK"
                ? "Before we start: switch the device off and unplug it (or remove the battery), and let it cool."
                : session.status === "DEVICE_IDENTIFICATION"
                  ? "Open the camera and show us the device so we're working on the right thing."
                  : undefined
            }
          />
          <AgentTranscript turns={turns} />
          {capturedFrameUrl && (
            <VisionOverlay
              frameUrl={capturedFrameUrl}
              turn={verificationTurn}
              analyzing={analyzingFrame}
              live={session.session_mode === "live"}
            />
          )}
          {error && (
            <p role="alert" className="text-sm text-verdict-danger">
              {error}
            </p>
          )}
          {cameraStepLive ? (
            <Button variant="primary" block onClick={() => setCameraOpen(true)}>
              Open camera
            </Button>
          ) : (
            <SessionControls controls={controls} onEvent={onEvent} busy={busy} />
          )}
          <div className="border-t border-line pt-3">
            <SessionControls controls={secondary} onEvent={onEvent} busy={busy} />
          </div>
        </>
      )}

      <CameraModal
        open={cameraOpen}
        title={
          session.status === "DEVICE_IDENTIFICATION"
            ? "Show us your device"
            : "Show the result"
        }
        subtitle={
          session.status === "DEVICE_IDENTIFICATION"
            ? "Point the camera at the device so we're working on the right thing."
            : "Hold the camera steady on the part you worked on, then tap below."
        }
        onClose={() => setCameraOpen(false)}
      >
        <CameraFeed ref={cameraRef} />
        <div className="mt-3">
          <SessionControls controls={controls} onEvent={onEvent} busy={busy} />
        </div>
      </CameraModal>

      {askOutcome && (
        <section className="space-y-3 rounded-xl border border-line bg-white p-4 shadow-card">
          <h2 className="text-base font-bold">Is your device working now?</h2>
          <div className="flex gap-2">
            <Button onClick={() => reportOutcome(true)} disabled={busy}>
              Yes, it works
            </Button>
            <Button
              variant="secondary"
              onClick={() => reportOutcome(false)}
              disabled={busy}
            >
              No, still not working
            </Button>
          </div>
        </section>
      )}

      {summary && <RepairSummaryView summary={summary} />}

      {expert && (
        <ExpertHandoff
          category={session.category}
          message={
            turns.length > 0 && turns[turns.length - 1].intent === "escalation"
              ? turns[turns.length - 1].message
              : "It's best to let a repair professional take a look from here. Here are repair places near you."
          }
          shops={summary?.nearby_shops ?? session.nearby_shops}
        />
      )}

      {terminal && onExit && (
        <Button variant="secondary" onClick={onExit} block>
          Back to the report
        </Button>
      )}
    </div>
  );
}
