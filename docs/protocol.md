# Prospective study protocol (not executed)

> **Status: no human-subject data were collected.** This document is a protocol and analysis plan.
> E6 reports the power calculation for this design. Nothing here is an empirical result.

## 1. Question

Does a precedence-aware, weighted-completion roadmap improve learning efficiency and plan
adherence relative to a conventional topic-list curriculum, for adults preparing for a data role?

## 2. Design

- **Within-subjects**, two conditions, four weeks.
- **Condition A (optimised):** roadmap produced by `sga_core` minimising `Σ w_j C_j` with
  prerequisite constraints; event-driven replanning at a 3% regret threshold.
- **Condition B (control):** the same skill set and role weights, ordered by a conventional
  topic list (no prerequisite optimisation), with manual replanning on request.
- **Counterbalancing:** participants are randomised to A-then-B or B-then-A. A two-week washout
  separates conditions; the washout task is role-neutral practice.
- **Blinding:** outcome assessors are blind to condition. Participants cannot be blinded to the
  interface, so the analysis controls for order and carry-over.

## 3. Participants

- Target population: adults 18+, preparing for a data analyst / data scientist role, fewer than
  two years of professional experience.
- Inclusion: access to a computer, 6–10 hours/week available, no prior completion of the target
  role's core skills.
- Exclusion: prior enrolment in a comparable structured program during the study, or inability to
  commit to four weeks.
- Recruitment: convenience sample from partner bootcamps and online communities, stratified by
  prior quantitative background.

## 4. Outcomes

**Primary**

- `T_competency`: hours of study until the learner reaches the role threshold on a proctored
  skills assessment (role-weighted score ≥ 0.7). Censored at the end of the condition.

**Secondary**

- `Z_proxy`: role-weighted completion time of the learner's actual completed sequence, computed
  from timestamped task completions.
- Plan adherence: proportion of planned tasks completed in the planned order.
- Replan count and version changes.
- Self-reported workload (NASA-TLX) and scheduling confidence (validated 5-item scale).
- Dropout and adverse events.

**Manipulation check**

- Participants in A report the roadmap as "prerequisite-aware" more often than B (binary item).

## 5. Procedure

1. Consent, demographics, prior-experience survey (15 min).
2. Baseline skills assessment (45 min).
3. Randomisation and condition allocation.
4. Four weeks of study, with task completion logged in the app.
5. Weekly 10-minute check-in; replanning events recorded automatically.
6. Post-condition assessment (45 min), workload and confidence surveys.
7. Two-week washout, then the second condition.

## 6. Analysis plan

- Primary: mixed-effects linear model for `log(T_competency)` with fixed effects condition, order,
  prior experience, and random intercepts for participant and cohort. Censored observations use a
  Tobit or Cox proportional-hazards sensitivity analysis.
- Secondary continuous outcomes: paired comparisons within participant, Wilcoxon signed-rank,
  Holm correction across the secondary family.
- Adherence and replan counts: beta-binomial / negative-binomial mixed models.
- Effect sizes: Cohen's dz for paired outcomes, with 95% bootstrap intervals.
- Missing data: intention-to-treat; multiple imputation (20 imputations) as sensitivity.
- Alpha 0.05, two-sided. Pre-register the primary model before recruitment.

## 7. Power

E6 simulates a paired t-test. At 12 learners, power is 17.1% / 35.0% / 71.1% for dz = 0.3 / 0.5 /
0.8. Reaching 80% requires approximately 34 learners for dz = 0.5 and 16 for dz = 0.8. With 20%
attrition, recruit at least 43 for a medium effect (34 / 0.8, rounded up).

The study is **underpowered at the protocol minimum of 12**. The minimum must be raised or the
study framed as exploratory.

## 8. Ethics and governance

- IRB/ethics approval before any recruitment; informed consent; right to withdraw.
- Data minimisation: store only task events, assessment scores, and survey responses; no resume
  text beyond the study period.
- Access control: per-participant tokens, encrypted at rest, audit log for exports.
- No deployment of the LLM extraction on real resumes without a separate consent and a human
  review step.
- Adverse-event reporting: excessive workload or distress triggers a check-in and optional
  withdrawal.

## 9. What would falsify the claim

- No reduction in `T_competency` and no improvement in `Z_proxy` relative to control.
- Higher dropout or workload in the optimised condition.
- Adherence lower than control, indicating the plan is impractical despite being mathematically
  better.
- Replanning triggers so often that plan stability collapses (Kendall τ below 0.8).
