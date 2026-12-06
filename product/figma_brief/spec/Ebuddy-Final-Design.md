# Ebuddy: Final UI/UX Design

**Personalised Learning Buddy for Students** · Inter IIT Tech Meet 15.0 · Adobe problem statement
Sample institute data: B.Tech EE & MME · Companion: **Mochi**

Live, clickable canvas: https://claude.ai/artifact/AocRJrSHhiACr8ARNJM9SB (page **"Final · PS-aligned"**; press Play on any frame)

---

## 1. Design thesis

The problem statement asks for a buddy that makes personalisation *useful and understandable rather than simply presenting AI-generated recommendations*. Most entries will build a dashboard: a sidebar, KPI cards and a chat box. Ebuddy deliberately avoids that pattern. Each screen is built around **one question a student actually asks** and uses a layout metaphor students already know:

| Student's question | Screen | Metaphor |
|---|---|---|
| "Who am I to this system, and how sure is it?" | **Assess** | A ledger: every fact keeps its source and weight |
| "What do I do right now?" | **Now** | A stage: one task, sized to your free time and energy |
| "Can I handle this, and what if I move X?" | **Degree timeline** | A video-editing timeline: courses are blocks on tracks across semesters |
| "Help me focus." | **Session player** | A music player: tracks, a play bar, synced "lyrics" |
| "What changes if my quiz goes badly or well?" | **Adapt** | Two futures, shown side by side with a diff |
| "Am I actually getting better?" | **Skill map** | A map whose nodes light up when skills are proven |
| "Why? What changed? Can I…?" | **Converse** | A chat with pinned context and visible memory |

**Navigation follows the PS loop instead of a menu.** Two global controls appear on every screen:

- **Degree scrubber** (top): S1–S8 as a video-style progress bar with a red "you · wk 7" marker. Tap a semester to see its story.
- **Loop dial** (bottom right): a 6-sector dial, one sector per PS stage (**Assess → Personalise → Learn → Practise → Adapt → Demonstrate mastery**), with Mochi in the centre as Home. On mobile it becomes a half-arc in thumb reach.

---

## 2. Brand and design system

Kept from the existing Ebuddy brand: cream graph-paper ground, heavy black display type, the cobalt "Your pace.", the saffron **E** mark, pink 3D **Mochi**, mono-caps labels and pill buttons. Removed: glass, gradient washes and decorative blobs. **Every surface is solid, and every colour means something.**

### Colour = loop stage (always)
| Stage | Colour | Hex | Text on it |
|---|---|---|---|
| 01 Assess | Saffron | `#F5B301` | Ink |
| 02 Personalise | Cobalt | `#2B3BB5` | Cream |
| 03 Learn | Mochi pink | `#F28AA5` | Ink |
| 04 Practise | Peach | `#F7B27A` | Ink |
| 05 Adapt | Lilac | `#C7B3F5` | Ink |
| 06 Mastery | Mint | `#5CC995` | Ink |

Neutrals: Ink `#140E10` (emphasis, primary actions), Paper `#F4EFE6` (ground with a 56 px grid), Card `#FFFCF6`, Line `#E3D9C9`, Sand `#EFE8DC` (inactive), Limit red `#B4234A` (used only for caps and violations).

### Type
- **Display**: Inter Tight 900, −4.5 % tracking (headlines, numbers)
- **Body**: Inter 400–800, 15 px / 1.5
- **Labels**: JetBrains Mono, uppercase, +14 % tracking, 8–11 px

### Motion: 3 durations, 2 curves
| Token | Value | Used for |
|---|---|---|
| Press | 150 ms, scale .94–.95 | every button |
| State | 350 ms, spring `cubic-bezier(.2,.9,.2,1.3)` | tile lift, toggles, tab swaps, block moves |
| Enter | 600–1200 ms, snap `cubic-bezier(.2,.9,.2,1)` | bars filling, cards rising with a 50 ms stagger |
| Ambient | loops | Mochi float and blink, live-dot pulse, orbit and dial rotation, typing dots |

Feedback motions: a wrong answer **shakes** (400 ms), a tick **pops**, side panels **slide**, dialogs **drop**, toasts **spring up** with Undo. `prefers-reduced-motion` turns every loop off.

### Accessibility
Real `<button>`, `<a>`, `<input>` and `<label>` everywhere. `aria-label` on icon-only controls, and role/aria on tabs, switches, dialogs and toolbars. Cobalt 3 px focus rings. Colour pairs chosen for ≥ 4.5:1 contrast, and states never rely on hue alone: ✓, !, dashed outlines and text labels back them up. Touch targets ≥ 40–44 px. The timeline supports ← → keys to move blocks.

---

## 3. Frames (13)

Frames are listed in journey order. "Try it" lists the working interactions in each prototype.

### 00 · Landing
Hero "Your plan. / Your pace." beside a large Mochi with a speech bubble. **Eight paths, one buddy** is a real control: picking a path re-tints Mochi and its halo and explains what the buddy does for that path. A tilted ink marquee carries the five promises. A 12-column bento shows the **six-stage loop**, each block holding a real slice of its screen. 8 goal tiles, then a final CTA.
*Try it:* Say hi or tap Mochi (squish and a new line), Spin, Colour, pick a path.

### 01 · Onboarding (5 steps)
About you → Your record (upload the grade card; Mochi lists what it read for you to confirm) → Your goal (8 paths) → Your time (hours and learning style) → Check and start. Five colour-coded step tabs with time estimates. An ink **"Your plan · building live"** panel fills one block per answer, so every question visibly earns its place.

### 02 · Assess: diagnostic and profile (PS 2.2)
- **4 sample students with different goals**, covering the PS personas: Ananya (EE, core power), Rahul (MME → software role; ML interest vs a C in linear algebra, mirroring PS profile S1024), Arjun (MME → UPSC; backlog, CGPA 7.05 on the 7.0 minor cut-off), Meera (EE → MS abroad).
- **Adaptive diagnostic.** A 5-rung difficulty ladder moves up after a right answer and down after a miss. The estimate band narrows, and the quiz stops early once it is confident (usually 5–8 questions). "Haven't studied this" drops a level with no penalty.
- **Profile ledger.** Every item records its **source** (Transcript / Assessed = strong; Self-declared = weak) and a **weight**, as the PS requires.
- **Gap to goal.** Evidence-weighted level vs what the goal needs. Mastered skills are explicitly *excluded* from the plan.
- **Interest ≠ evidence card.** Surfaces the conflict and offers *close the gap / reassess the goal / keep both (with load warning)*.

### 03 · Now (home)
- One task on a big stage, **sized to real free time** ("52 min free before EE391 Lab at 14:00").
- **Energy check** (Drained / Okay / Fired up) resizes the task to 15 / 45 / 60 min. Mochi's face and message change with it.
- Mochi speaks first and offers reply chips. "Skip today" re-balances the week, with Undo.
- **The queue** is a fanned deck: tap a card to pull it onto the stage; "Tonight instead" snoozes a task.
- **This week** shows 7 liquid tubes against a dashed daily-target line. Tap a day to see what happened.

### 04 · Personalise: degree timeline (PS 2.3)
- Semesters run left to right. Each course is a **block on a track** (Core, Electives, Labs, Catch-up, Practice, Goal), and block width is credits or hours (toggle).
- **Tracks panel** with show/hide and lock buttons. Core is locked by the institute: try to move a core course and it shakes and explains why.
- **Per-semester credit meters** run green → saffron → red past the 26-credit cap.
- Select a block and press ← →, or use the semester buttons in the panel on the right. Everything re-validates live.
- **9 live checks**, all from PS 2.3:

| Check | What it verifies |
|---|---|
| Credit cap | Every semester ≤ 26 credits |
| Credit minimum | Every semester ≥ 16 credits |
| Prerequisites | Courses in order (red ! badges on blocks that break it) |
| Semester offering | Odd/even semester rules |
| Minor eligibility | CGPA 7.4 ≥ 7.0 |
| Student's own rule | Max 1 lab per semester |
| Online credits | NPTEL ≤ 6 credits |
| No repeated content | No mastered content repeated (3 skipped) |
| Weekly hours | Hours fit the 12 h week |

- Plus: a **Parking** lane for the optional minor, Undo/Redo, **"Mochi, auto-fit"** to fix cap and prerequisite problems, and **Save as v4** (versions kept). Every block cites its course code.

### 05 · Learn & practise: session player
- **Left:** the session is an album with 4 tracks (warm-up flip cards, watch, practise, reflect), with an equaliser on the current track.
- **Centre:** the stage for the current track.
- **Right:** the transcript is **synced like song lyrics** (tap a line to jump). In Practise it becomes **blurred hint cards** you tap to reveal.
- **Bottom play bar:** prev / play / next, a 4-segment session scrubber, speed, **focus mode** (fades the side panels), and Exit.
- Practice checks real answers (−3 dB, −20 dB/decade, −45°). A reflection line is required before Finish because it is evidence. The completion screen links to the skill map.
- *Active practice, not passive consumption (PS 2.3).*

### 06 · Adapt: same student, two futures (PS 2.4 + "Demonstrating adaptation")
- **Simulated signals:** mid-sem score, attempts per question, time spent vs expected, module completion, topics missed. Presets: **Weak mid-sem** vs **Strong mid-sem**.
- **Weak scenario:** adds the Signals refresher and NPTEL weeks 3–4, paces EE303 later, drops the GATE stretch questions.
- **Strong scenario:** skips mastered intro content, adds a Nyquist module, pulls EE452 into Sem 6, adds GATE PYQs.
- Every change shows **what** (course codes), **because** (which signal) and its **source**.
- **Student override:** Reject shows the trade-off plus the best valid option.
- **"Ask for a change"** handles requests that break a rule: *Not possible*, the rule that blocks it, and the **best valid option** (PS: say clearly when a request is not possible).
- Accepted changes save as a new plan version, with the change history kept.

### 07 · Mastery: skill map (PS 2.4)
- Lanes run Maths → Signals → Systems → Power → Where it leads. **Every line is a real prerequisite.**
- Node states: Proven (mint ✓), Practising, Learning, Locked. A node whose prerequisites are done glows as "ready", and the edges to the next unlock pulse as dashed lines.
- **Light the path to** Smart Grid / Protection / GATE highlights the chain to that goal and counts what's left.
- Clicking a node focuses its prerequisites and unlocks. The side panel shows evidence and **+ Add evidence**; 3 pieces of evidence make a skill Proven.
- **Goal-readiness panel:** ≥70% on a timed mock, path skills proven, an end-to-end project, labs. *"Completed a course ≠ proven."*

### 08 · Explain and converse (PS 2.5)
- **Always-in-context bar:** goal, constraints, plan version and latest evidence, never lost as the chat grows.
- **Long-term memory panel:** goal, constraints, evidence history, plan versions, past decisions, preferences, each with its source. The student can make Mochi forget any item.
- **Demo turns:**
  - a side question, answered, then back to the plan
  - a **vague goal**, which gets a clarifying question with options
  - "What changed?", which explains the plan diff
  - "Have I mastered it?", which answers *completed vs proven*
  - a **prompt injection**, which gets a safe refusal
- Every claim cites course codes or resources, collected in **Sources in this chat**.
- The **LLM vs deterministic split** is shown in the UI: credits, rules and scheduling are computed; explanations are written by the AI.

### 09 · Choose electives
Slot tabs show deadlines. Search, sort and 4 filters, with **"No clashes" on by default**. Each card shows a match ring with its reason in one sentence, workload, timetable clash and seats left. A ranked basket (up to 3) shows the **projected semester load against the cap**. Compare any 2–3 courses side by side, then Confirm with Undo.

### 10 · Goals and pathways (PS: goals can change)
8 goal tiles with a **readiness meter** for each. **Preview one** shows what the buddy does, the plan diff and a 5-step milestone line. **Compare two** gives a side-by-side table. Switching opens a confirmation dialog ("All 31 courses and grades stay · proven skills stay proven · plan rebuilds as v4"), then a toast with Undo.

### 11 · Pocket (mobile, 390 × 844)
One card with a **real swipe gesture**: drag right to stamp **GO!** and start, left to stamp **LATER** and snooze. The card tilts with your thumb and Mochi reacts. Energy pills, a mini degree scrubber, and the **6-stage half-arc dial** with Mochi as Home.

### 12 · Design system and motion
Six stage colours, neutrals, the type scale, components (buttons, tags, nav item, switch, check, decision block) and live motion demos.

---

## 4. Problem-statement coverage

| PS requirement | Where it is designed |
|---|---|
| Core loop: Assess → Personalise → Learn → Practise → Adapt → Demonstrate mastery | 6-sector loop dial on every screen; landing "Six steps, one loop"; one frame per stage |
| 2.2 Diagnose: knowledge, background, goals, pace, constraints | 02 Assess: persona header, constraint chips, ledger, gap to goal |
| Evidence reliability: record the source and weigh it | 02 ledger: source badge and weight per item |
| Identify gaps vs goal | 02 Gap to goal |
| 2.3 Plan satisfies every constraint and is verifiable | 04 Timeline: 9 live checks, red ! badges, auto-fit |
| Don't assign mastered content | 02 "excluded" line; 04 check "3 skipped"; 06 strong path skips intro |
| Active practice | 05 practice with answer checking and progressive hints; reflection as evidence |
| Milestones beyond coursework (projects, internships, exams) | 04 Goal track (internship, placements); 10 milestone line; 02 Meera timeline |
| 2.4 Adapt to scores, attempts, time, misses, completion | 06 signal sliders and presets → plan diff |
| Interest ≠ evidence: surface it, adjust, reassess | 02 conflict card; 08 vague-goal clarifier; 10 pathways |
| Completed vs proficient | 07 Proven needs 3 pieces of evidence; readiness panel; 08 "Have I mastered it?" |
| Goal-level mastery (mocks, projects) | 07 goal-readiness criteria |
| 2.5 Explain why, what changed, what's next | 04 "Why it's here"; 06 "Because…" and history; 03 "Why this?"; 08 explanations |
| Multi-turn, side questions, return to plan | 08 side question → back-to-plan chips |
| Context never lost; long-term memory | 08 always-in-context bar and memory panel (with forget) |
| Clarifying questions for vague goals | 08 vague-goal demo |
| Student overrides and trade-offs | 06 Reject → trade-off + best valid option; 10 confirmation dialog |
| "Say clearly when not possible" + best valid option | 06 Ask for a change |
| Several dissimilar goals | 02 four personas; 10 eight paths |
| UX list: onboarding, diagnostic, plan, learning, progress/mastery, feedback, explanation | 01, 02, 04, 05, 07, toasts and feedback blocks throughout, 08 |
| Safe handling of off-topic requests and prompt injection | 08 injection demo; "Mochi never" rules |
| LLM vs deterministic split | 08 "How Mochi answers" card |

### Evaluation dimensions, as seen in the UI
- **Personalisation (15%):** every plan item cites its course code, a reason and the checks it passes.
- **Adaptation (15%):** frame 06 is a ready-made demo for the jury, showing the strong vs weak mid-sem quiz case.
- **Mastery (15%):** a short adaptive diagnostic, and skills proven by evidence.
- **UX (15%):** one question per screen, solid colour-coding, micro-interactions with Undo, memory and context made visible.
- **Product thinking (15%):** personas, edge cases and the success signals below.

---

## 5. Personas used in the prototype

| | Ananya Roy | Rahul Verma | Arjun Das | Meera Iyer |
|---|---|---|---|---|
| Programme | B.Tech EE, Y3 (Sem 5) | B.Tech MME, Y2 | B.Tech MME, Y3 | B.Tech EE, Y3 |
| Goal | Core power-systems role | Software engineering role | UPSC civil services | MS (power electronics) |
| Key evidence | EE201 C; Fourier 38% | DSA 32%; Linear algebra C | MM203 backlog; CGPA 7.05 | CGPA 8.9; writing 55% |
| Self-declared | Loves power electronics | ML interest | Optional: Sociology | Reads papers comfortably |
| Constraint | 12 h/wk, cap 26 | 8 h/wk; not DM + DSA together; 6 cr headroom | 15 h/wk; minor cut-off | GRE by Aug, apps by Dec |
| Edge case | Interest ≠ evidence | Interest ≠ evidence (mirrors S1024) | Backlog + cut-off | Timeline risk |

---

## 6. Suggested success signals to instrument
- Share of students who follow their plan for 4+ weeks (Now-screen starts per week)
- Change in diagnostic estimate between Assess runs
- Accept / reject rate of Adapt changes, and how often a rejected change's alternative is chosen
- Evidence items per proven skill, and time to proven
- Student rating of recommendations (Helpful on Mochi answers)

---

## 7. Files in the zip
- `renders/`: PNG of every final frame (00–12), rendered in the real canvas viewer
- `frames/`: source of every frame (`*.dc.html`) plus `canvas.json`, the canvas layout with all design-rationale notes. These run inside the Design canvas; open the live link above to interact.
- `Ebuddy-Final-Design.md`: this document

*Sample data (courses, grades, personas) is illustrative. Replace it with the institute's catalogue and your survey results.*
