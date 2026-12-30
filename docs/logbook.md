# Logbook

One flowchart of decisions over time, oldest at the top. Legend:

- Green: chosen. Grey with ✗: dropped option. ★: a fix worth remembering.
- Every node names its record; the links are listed under the chart.

```mermaid
flowchart TB
    S["Dec 5 · Spec v1: local, spoken tutor, JLPT N5–N1, no romaji<br/>(spec)"]

    S --> M1["Dec 6 · First model: gemma3:4b<br/>(model-choice)"]
    M1 --> M2["Dec 6 · Switch to Qwen3.5 9B, thinking off<br/>(model-choice, PR #8)"]
    M1 -.- MX["qwen3:8b, qwen2.5:7b, Shisa 3B ✗"]
    M2 -.- F1["★ Strip romaji asides from replies (PR #8)"]

    M2 --> V["Dec 6 · Voice: VOICEVOX 四国めたん on the CPU<br/>(voice-choice)"]
    V -.- VX["ずんだもん, 青山龍星 ✗"]
    V -.- F2["★ Clear VOICEVOX errors (PRs #11, #12)"]
    V --> A1["Dec 6 · Speech-to-text: ReazonSpeech on the CPU<br/>(model-choice, voice design)"]
    A1 -.- AX["Whisper (5 s on CPU, squeezes LLM on GPU) ✗"]

    A1 --> R["Dec 6 · Review after the conversation<br/>(review design)"]
    R --> AV["Dec 7 · Avatar: three.js + three-vrm, pixiv sample<br/>(avatar-choice)"]
    AV --> SC["Dec 7 · Scene pictures, 18 places<br/>(scene-pictures)"]
    SC --> UI["Dec 7 · New look: horizontal layout, Ocean theme<br/>(UI design)"]
    UI -.- UX["Text reveal effect ✗ (PR #41)"]
    UI -.- F3["★ Keep the tutor model loaded between replies (PR #45)"]

    UI --> G["Dec 8 · Plan 6 avatar gestures: parked (needs GPU)<br/>(0002)"]
    G --> C["Dec 8 · Opt-in cloud LLM, voice stays local<br/>(0002)"]
    C -.- CX["Cloud for everything, voice included ✗"]
    C -.- F4["★ Cloud errors name the host only (PR #51)<br/>★ Privacy notice on the review screen (PR #53)"]

    C --> W0["Dec 5–11 · Earlier agent process<br/>(0003)"]
    W0 -.- WX["Superpowers, watch_pr.sh, grok-review,<br/>Mistral Vibe as builder ✗"]
    W0 --> W1["Dec 16 · Planner–builder–evaluator workflow<br/>(0001)"]
    W1 --> W2["Dec 23 · Workflow dropped: too heavy<br/>(0001)"]
    W2 --> W3["Dec 23 · Claude does small jobs, Mistral + Gemini loop for big ones, no PRs<br/>(0005)"]

    classDef chosen fill:#d5e8d4,stroke:#82b366
    classDef dropped fill:#cccccc,stroke:#999999,color:#666666
    classDef fix fill:#fff2cc,stroke:#d6b656
    class S,M2,V,A1,R,AV,SC,UI,C,W3 chosen
    class M1,MX,VX,AX,UX,CX,WX,G,W0,W1,W2 dropped
    class F1,F2,F3,F4 fix
```

## Records

- spec: [2026-12-05-japanese-tutor-design](specs/2026-12-05-japanese-tutor-design.md)
- model-choice: [2026-12-model-choice](decisions/2026-12-model-choice.md)
- voice-choice: [2026-12-voice-choice](decisions/2026-12-voice-choice.md)
- voice design: [2026-12-06-voice-design](specs/2026-12-06-voice-design.md)
- review design: [2026-12-06-review-design](specs/2026-12-06-review-design.md)
- avatar-choice: [2026-12-avatar-choice](decisions/2026-12-avatar-choice.md)
- scene-pictures: [2026-12-scene-pictures](decisions/2026-12-scene-pictures.md)
- UI design: [2026-12-07-ui-design](specs/2026-12-07-ui-design.md)
- 0001: [use planner–builder–evaluator workflow](decisions/0001-use-planner-builder-evaluator-workflow.md)
- 0002: [opt-in cloud LLM](decisions/0002-opt-in-cloud-llm.md)
- 0003: [how agents worked before the workflow](decisions/0003-how-agents-worked-before-the-workflow.md)
- 0004: [reply timing is a report, not pass/fail](decisions/0004-timing-report-only.md)
- 0005: [Claude, Mistral, Gemini loop without PRs](decisions/0005-claude-mistral-gemini-loop.md)
- 0006: [start on Cloud when a key is set up](decisions/0006-start-on-cloud-with-a-key.md)
- 0007: [pstack instead of the Mistral and Gemini loop](decisions/0007-pstack-instead-of-the-loop.md)
