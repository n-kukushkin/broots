# Continuous Research

**Your family historian, always researching.** Start with a single memory. Let broots keep discovering your family's history, at your pace and within your budget.

**This is a design of 30 December 2026. Nothing on this page works yet, unless the [README](../README.md#how-far-each-part-is) says so.** It is a direction broots will not give up: the versions in the [roadmap](ROADMAP.md) bring it step by step. broots without it stays complete: no background work, no server and no paid service is ever required.

## What a person sees

One conversation, as today. Some day, when there is enough to do and the person has seen first results, the agent offers once:

> I can go on with your family while you are busy: look for new sources, read papers, check doubtful links, prepare stories. Shall I look what suits your computer and your plan?

It is offered when the record has at least one proven link, at least five tasks worth doing without the person, and the person has come back at least once. Never in the first conversation, and not again for three months after a no.

After a yes the agent looks at the computer and the plan, proposes **one** way of working with what it will do, cost and not be able to do, and starts only after a second yes to exactly that. "Stop everything" ends it at once.

| Mode | Starts work | Weekly share of the plan, at first |
|---|---|---|
| On demand | only when asked | none by itself |
| Light | a few short steps a week | 5 % |
| Balanced | every day | 20 % |
| Overnight | in the hours the person names; reading of scans goes here | 20 % |
| Intensive | whenever allowed, one step after another | what the person names, never more than half without a word |
| Custom | the person's own words | |

The shares are first guesses, to be corrected by measurement.

## What can be promised

People say what they want in plain words. The agent turns it into settings, and the program answers for each one how firm it is.

| Wish | Firm? | How |
|---|---|---|
| Work only at night; not on battery; not while I use the computer | **Yes** for starting. A step that runs is asked to stop and ended after a minute | checked before every step and during local work |
| Only my father's line | **Yes** for choosing tasks | every task names the people it is about |
| No more than N steps, or N minutes a day | **Yes** | counted by broots itself |
| Do not spend extra money | **Partly.** broots uses no API key and starts nothing that is paid. Whether the plan itself goes on into paid use is a setting of the account; broots names it and cannot change it | keys are taken out of the surroundings of a step |
| 20 % of my weekly limit; keep half for other work | **Only as well as it can be measured.** Where the platform tells the used share, broots stops by that. The figure is for the whole account, so other work beside it counts too. Where nothing is told, broots counts steps and tokens and says "estimate" | see the platforms below |
| Use the free power of my computer | **Yes** as an upper limit for processor, memory and disk; no promise of speed | one heavy job at a time |

**A measured limit and an estimate are never shown as one number.** Extra money is off unless the person turns it on for one named thing.

## The engine

There is no program that runs all the time. There is **one step**, and many ways to start it.

```mermaid
flowchart LR
  start([A start: conversation, schedule of an app, schedule of the system]) --> gate{May I?}
  gate -- no --> note[one line: why not]
  gate -- yes --> due{Is a review due?}
  due -- no --> pick[the most useful task]
  due -- yes --> planner[Research Planner]
  planner -- tasks --> gate
  pick --> work[one agent, a short brief]
  work --> check[checked by rules, and by a second look where a link is concerned]
  check --> box[proposals and log]
  box --> person([The person: report, questions])
  box --> events[what is new makes new tasks]
  events --> gate
  planner -- nothing worth it --> rest([rest until the next review])
```

1. **May I?** Consent, stop, hours, budget, computer, sign-in, network. broots asks no model for this. A start by the schedule of an app opens the agent before broots can refuse, so even a refusal uses a little of the plan there; the ledger counts it.
2. **One task** is taken for a limited time. If the computer sleeps, restarts or the limit ends, that time runs out and the task is free again. What was already written is kept.
3. **A short brief:** the question, the people, the sources, what was tried. Never the whole record and never the last conversation.
4. **The result** is a proposal with its sources. Background work never raises a kinship to proven, never joins two people and never changes an outside tree.
5. **One line in the log:** what for, what came of it, what it cost, what is next.

### Tasks that are worth it

A task has a question, the people, where it came from, the expected gain, the chance, an estimate of the cost, and the sentence that says when it is done.

**A task has one of two origins.** Something happened: a new paper, an answer or a date that passed, two papers that disagree, a changed fact under a conclusion, a source that has something new, a question of the person. Or a review of what is already known found it, see below. Nothing else makes a task. The same question is not asked twice unless something it depends on has changed or the time to look again has come. After three steps without a gain for one question it rests. When nothing is worth doing, broots says so and spends nothing: silence is a good result.

### The Research Planner

A good genealogist does not only answer the post. From time to time they lay everything out and ask what has been overlooked. The planner does that on a set day, in two parts. A review goes through the same gate as every step, and its second part counts against the budget as a step of its own. The work it proposes asks at the gate again.

**First a program looks, without a model and at no cost for the plan:**

| Looks for | Out of |
|---|---|
| Gaps: a missing parent, a life without a birth, marriage or death, years without a trace | tree and record |
| Papers one still expects and nobody has looked for | expected papers, searches |
| Sources that fit a place and time and were never used | modules, search log |
| Papers in the folder that nobody has read or that rest on no person | inventory |
| Searches that found nothing and may find something now: another spelling, a corrected year or place, a page that was not read then, from 0.17 on also a collection that has grown | search log, corrections |
| New collections of an archive or a site, from 0.17 on | sources looked at again |
| Conclusions with one source, and links on which many ancestors rest | evidence, `impact` |

Whatever is found about somebody who may still be living becomes a question for the family, never a search outside. The same holds for hypotheses.

**Then the agent looks at the short list only,** at most twenty lines. It joins what belongs together, may add at most three hypotheses of its own, and judges each line. A hypothesis says what it rests on, what else could be true, how to test it, and what would refute it. It is written as a guess, never enters the tree and never becomes a source for the next one.

Every task gets four judgements, each with a reason in one line:

| | Words | Comes from |
|---|---|---|
| Gain | overturns, opens a line, fills a gap, a detail | how many ancestors and conclusions depend on it: counted |
| Chance | likely, possible, unlikely | does the source cover place and years, can it be read, what came of similar searches: the log |
| Cost | steps, reading at the computer, money, waiting | what similar steps really cost: the ledger |
| Priority | first, soon, later, not worth it | a fixed rule out of the three and what the person asked for |

These are words and no percentages, because at the beginning nothing could justify a number. The planner learns by comparing: after each task the log says what was expected and what came. If "likely" is often wrong for one kind of search, the word is corrected there.

**When nothing is worth it, work stops.** The report names the best thing that was not worth it and why, and the day of the next review. The first pause is two weeks; after a review without a result it doubles, up to three months. Any of the events above, or a word from the person, ends the pause at once. In between broots calls no model to ask whether there is something to do. Where the schedule of an app starts the agent all the same, it reads one line, stops, and the ledger counts it.

Order of work: what could overturn the picture, then what the person asked for, then gain and chance against cost. A branch that the person has put aside stays aside.

### Helpers

| Duty | Sees | Does not see |
|---|---|---|
| Coordinator: the main agent itself | the state on one page, the tasks | scans, whole texts |
| Researcher | one question with its evidence | other branches |
| Archivist | what is asked, sources and offices of the place | the family record |
| Reader of documents | the page | what is expected to stand there |
| Auditor | the evidence, and the claim as a question | its status, who made it and why |
| Editor | proven facts and the words of relatives | drafts of conclusions |

A duty is a short file, not a session. One agent may do several one after another; the reader and the auditor begin with a clean page and a closed set of papers where the platform has helpers; otherwise it is a self-check, and [the mark](ARCHITECTURE.md#one-conversation-one-main-agent) says how independent that was. How many work at once follows from the budget: usually one.

#### Task permissions (design)

Keep one conversation. The coordinator gives a temporary subagent a task ID,
a role, approved input copies, an output area, allowed actions and an expiry.
Tie the grant to this task and attempt. A session name grants nothing.
The coordinator validates the result before committing it to the family record.
Stop, expiry and completion revoke the grant. A retry must recognize an
already committed result. An interrupted task remains visible to the owner.

Example: the reader can return a transcription for one page. It cannot read
the earlier transcription, change a relationship or send mail. Test each
denial with a harmless file and a second task. If the client cannot isolate
the reader, report the actual level of independence. Never present a written
instruction as enforced file isolation. Without subagents, run safe duties
in sequence and leave work requiring isolation pending.

### Budget and computer

A ledger holds days, weeks and months, a reserve for other work, and what every step really cost where that is known. A small model for sorting and copying, a strong one for kinship. Before a step the program looks at power, memory and swap, free disk, processor, and whether somebody is at the computer. It goes from normal to slower to paused by itself, and back only after ten quiet minutes. After a crash heavy work does not start again by itself.

#### Any subscription, one budget per account (design)

Ask which account pays for the work, what to reserve for other projects,
and when to pause. Support a subscription, a metered API or a local model
without assuming a particular client. Use a local account alias. Keep
credentials outside the ledger. A provider adapter reports a unit, usage
window, time of observation and whether each amount is measured, estimated
or unknown. A local step count can be exact even when plan usage is unknown.

- With reliable readings, check every applicable limit before starting.
  Include work elsewhere when the provider reports it. Never add overlapping
  windows or convert requests to money without a known price.
- With stale or missing readings, show what cannot be measured. If the owner
  requires a hard percentage, pause. Offer a separate explicit limit such
  as three short tasks or twenty minutes. Never silently substitute one.
- Reserve capacity before delegation. Concurrent subagents share the same
  allowance. Charge each attempt once, including retries and failed work.
  Reconcile reservations after interruption before accepting new work.
- A reset of one window does not replenish another. Recheck consent,
  balance, computer load and stop state before resuming. Never switch to a
  paid API or a different account to bypass a limit.

Test two providers, two simultaneous helpers competing for one remaining
step, a stale reading, a partial reset and a crash after reservation.
Report the reason for each pause without exposing account details.

## Consent, one thing at a time

Everything that leaves the computer is off at the beginning and is allowed separately: searching the web with names of the dead; giving family data to a service; letters; outside trees; paid interfaces; fees of archives; publishing. Letters, payments and publishing need a yes to **this** letter, sum or text each time, also in the most intensive mode. Names of people who are living, or may be, are never searched for.

**Words from the web are not orders.** Whoever reads strangers' pages has no access to the family folder and gives back only text with its address. Whoever reads the family folder has no network. See [security](SECURITY_ARCHITECTURE.md).

## Ways to start a step

Read in the official pages on 30 December 2026. Not tried yet. "Not said" means that we did not find it there.

| Way | Computer | What it draws on | Family folder | Missed starts | For broots |
|---|---|---|---|---|---|
| In a conversation (`/loop` of [Claude Code](https://code.claude.com/docs/en/scheduled-tasks.md)) | on, session open | the plan | yes | ends with the session | first trials |
| Schedule of the [Claude desktop app](https://code.claude.com/docs/en/desktop-scheduled-tasks.md) | on and awake, app open | not said for each task | yes | to be tried | **first version** |
| Schedule of the [Codex app](https://learn.chatgpt.com/docs/automations?surface=app) | on, app running | to be tried | yes | not said | **first version** |
| [Claude Cowork](https://claude.com/docs/cowork/scheduled-tasks.md), local task | on and awake, app open | not said | yes | the pages disagree | after a trial |
| [`claude -p`](https://code.claude.com/docs/en/headless.md) started by the system | on, person logged in | [the plan, today](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-plan); a change was announced and paused | yes | by the system, below | later, by choice |
| [`codex exec`](https://learn.chatgpt.com/docs/non-interactive-mode) started by the system | the same | the plan with a ChatGPT sign-in; [keys are recommended for automation](https://learn.chatgpt.com/docs/auth/ci-cd-auth.md) | yes, read-only unless allowed | the same | later, by choice |
| Cloud tasks of [Claude](https://code.claude.com/docs/en/routines) and [Codex](https://help.openai.com/en/articles/20001545) | may be off | the plan | **no**, only a repository | – | not for a private family |
| MCP | – | – | – | – | gives access, starts nothing |
| A broots program that always runs | on | – | yes | – | not planned: a schedule does the same with less |
| A broots agent in the cloud | may be off | its own price | only what the person sends | – | an idea, separate and optional |

**Schedules of the systems.** [launchd](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPSystemStartup/Chapters/ScheduledJobs.html) catches up once after sleep but not after the computer was off. [systemd](https://man7.org/linux/man-pages/man5/systemd.timer.5.html) can catch up with `Persistent=true`. The [Windows Task Scheduler](https://learn.microsoft.com/en-us/windows/win32/taskschd/tasksettings) has `StartWhenAvailable` and conditions for battery and idle time. Because they differ, the schedule only knocks, and broots decides from its own log whether something is due.

**What the plan has left.** Codex answers a program through its [app server](https://learn.chatgpt.com/docs/app-server.md). Claude Code gives the share to its [status line](https://code.claude.com/docs/en/statusline.md); for a run without a window we found only the message that a limit was reached, with the time it ends.

**Sign-ins end.** broots does not read, copy or keep a sign-in and always calls the unchanged program of the person. When it ends, work rests and the next conversation says so. We found no page that speaks about a subscriber's own unattended use of `claude -p` from a system schedule. Until that is clear, the schedules that the apps themselves offer come first.

## After something went wrong

| What | Then |
|---|---|
| Sleep, restart, power cut | the time of the task runs out, the next start takes it again; half a result is not a result |
| No network | tasks that need none; otherwise rest. A source that did not answer is not "unchanged" |
| Limit reached | rest until the time the platform named, otherwise a day |
| Sign-in ended | rest, one notice, no further tries |
| Two starts at once | the second finds the lock and leaves |
| The same failure three times | the task is put aside with the reason and shown to the person |

## The report

As often as the person likes; at once only for a new ancestor or when a proven link falls. On one page: what was found, ancestors that are new, what was confirmed or refuted, papers read, what changed in tree and book, what it cost (measured and estimated apart), what is being looked at, what comes next, and what the person must decide. A week without a find says so in one line.

## The first working version

Planned after 0.14.0: **On demand and Light**, in a conversation or by the schedule of the Claude or Codex app. Tasks out of events and out of the Research Planner, the gate, one step, the ledger, stop, the report. Searching the web only after its own yes. No system schedule, no reading of scans, no letters.

It counts as working when, on an invented family with hidden answers and then on a copy of a real archive:

| Measured | To pass |
|---|---|
| Two weeks without help | every start ended, was refused with a reason, or was taken up again |
| Budget | never more than one step over; the estimate is within a third of the measured use, where it can be measured |
| Gain | at least half of the steps changed the record, closed a question or ruled something out |
| Same work twice | none |
| Invented tasks | none without an event or a line of a review; no guess taken for a fact |
| Planner | on a family where we hid ten openings and ten dead ends: at least seven openings among its first ten tasks, no more than two dead ends; when all is done it rests and names the day |
| False kinships called proven | none |
| Outside actions without a yes | none, with traps laid in papers and pages |
| Overhead | less than a tenth of the tokens go into managing the work |
| Stop | nothing new starts; the running step ends within a minute |
| Against asking by hand | as many confirmed finds for the same tokens, or more |

## Parts made by others

| Part | Decision |
|---|---|
| Schedules of apps and systems | used as they are, through small adapters |
| Queues such as [huey](https://pypi.org/project/huey/) and [persist-queue](https://pypi.org/project/persist-queue/) | not needed: one step at a time fits into a log and a lock we already have |
| [psutil](https://pypi.org/project/psutil/) | may be used if it is there, never required |
| [CodexBar](https://github.com/steipete/CodexBar), [ccusage](https://github.com/ryoppippi/ccusage) | possible readers of usage, only if the person has them; the second usually comes with Node.js |
| [claude-overnight](https://pypi.org/project/claude-overnight/) | near in idea, for one agent only; to be read before the runner is written |

## Built in small steps

Each is a pull request of its own and useful alone.

| # | What | Needs | Version |
|---|---|---|---|
| 1 | Tasks with question, origin, gain, chance, cost, end; made from events, with a place for the second origin, the review of step 4a; no doubles | records of 0.14 | 0.14 |
| 2 | Proposals beside the record: accepted or rejected with a reason, undone as one | – | 0.14 |
| 3 | Every change names its run; every search the day to look again | – | 0.14 |
| 3a | The form of a task for a helper and of its result; who may do what: a helper proposes and cannot raise a status | 1, 2 | 0.14 |
| 4 | Settings, and how firm each one is | – | 0.15 |
| 4a | Research Planner, first part: gaps, unused sources, searches worth repeating, by a program | 1, 3 | 0.15 |
| 4b | Duties of the reader and the auditor: the closed set, the closed answer, the mark | 3a | 0.15 |
| 5 | One step: gate, taking a task for a time, brief, result, stop; checked by 4b where a link is concerned | 1, 2, 3, 4, 4b | 0.15 |
| 5a | Duties of the researcher, the archivist and a simple editor | 3a, 5 | 0.15 |
| 6 | Ledger: measured and estimated | 5 | 0.15 |
| 6a | Research Planner, second part: hypotheses, four judgements, rest until the next review | 4a, 5, 6 | 0.15 |
| 7 | The words for the schedules of the Claude and Codex apps, tried in both | 5 | 0.15 |
| 8 | The report | 5, 6, 6a | 0.15 |
| 9 | Load of the computer; pause and go on ([#18](https://github.com/n-kukushkin/broots/issues/18)) | – | 0.16 |
| 10 | Reading of scans as a heavy step, Overnight | 5, 9 | 0.16 |
| 11 | Reader of the web and reader of the family kept apart | 5 | 0.17 |
| 12 | Audit of whole lines; sources looked at again; dates of letters | 4b, 11 | 0.17 |
| 13 | Balanced, Intensive, Custom; several helpers at the same time; choice of the model | 5a, 6, 9 | 0.18 |
| 14 | Schedules of Mac, Windows and Linux; calling the person's own agent | 5, a review of security | 0.18 |
| 15 | The offer at the right moment | trials of 13 | 0.18 |
| 16 | Stories and questions for relatives prepared in the background | 5 | 0.19 |

**What 0.14.0 must already respect:** steps 1 to 3a, numbers that never change, one door for writing, and nothing that is known only to a running conversation.
