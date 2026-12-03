# Experiment Plan

Status: roadmap, last updated 2026-12-01. Phases 1 to 4 have been carried
out and phase 5 in part (see the table). On 2026-11-24 the user extended the
mechanism with two-epoch lookahead and asynchronous prefetching; phases 7 to
9 are the work that follows from it. **On 2026-12-01 the user refocused the
roadmap (decision D012): the section "Refocused roadmap (2026-12-01)" below
sets the priorities and replaces the lists of next steps in the later
sections, which are kept as the record of how the work got here.** The plan
is provisional and each phase can be changed or dropped based on what the
previous phase shows.

Conventions:

- An experiment is named `YYYY-MM-DD-<short-name>`, after the day it starts.
  Names are never reused.
- Everything about one experiment lives in `experimental_results/<name>/`:
  `plan.md`, `summary.md` (from [experiments/TEMPLATE.md](experiments/TEMPLATE.md)),
  metadata, small tables and figures. These directories are local and not
  tracked by Git.
- The tracked record is one row per experiment in
  [experiments/INDEX.md](experiments/INDEX.md).
- Large raw results: `$CXL_TRAINING_DATA_ROOT/results/<name>/`.
- Every result is labeled as real hardware, simulation, or analytical.
- **Before an experiment is proposed** (rule of 2026-12-01, D012) its plan
  states: (1) which research question it addresses; (2) which unresolved
  hypothesis it tests; (3) what it adds to what earlier experiments already
  show; (4) whether a smaller experiment or a simulation can answer the same
  question. An expensive experiment that only refines an existing number is
  not proposed. Hardware runs that read terabytes need the user's approval.

## Phase overview

| Phase | Topic | Answers | Status |
|---|---|---|---|
| 0 | Repository and storage setup | — | Done (2026-11-11) |
| 1 | Workload characterization | Is there an I/O problem to solve, and when? | Done 2026-11-16 as `2026-11-16-workload-io-validation` and `2026-11-16-loader-gpu-scaling`: not for jobs with two or more read streams on the available GPUs, alone or as eight concurrent jobs; yes for jobs with exactly one read stream; analytically from about 15 concurrent jobs otherwise. Measured on 2026-11-17 (`2026-11-17-multi-gpu-io-saturation`): yes from about 12 jobs with two read streams per job and from about 16 to 17 jobs with eight; 20 jobs wait 20% to 26% of the time and memory-resident input removes it. The decision gate below applies. |
| 2 | Cache policy baselines | Does policy matter under limited capacity? (RQ1, RQ2) | Done in simulation on 2026-11-12: `2026-11-12-cache-policy-replay` (first pass) and `2026-11-12-cross-job-known-order` (known-order policy against per-job caches, a Quiver-inspired replay, and an offline reference) |
| 3 | Storage and CXL measurements | How fast are the real storage and CXL paths? | Done 2026-11-15 as `2026-11-12-remote-cxl-data-path`: direct BeeGFS, remote DRAM, and remote CXL paths, admission, concurrent reads and writes, I/O replay |
| 4 | Minimal CXL cache prototype | Can a basic cache work in the data-loading path? | Done 2026-11-17 as `2026-11-17-cxl-cache-integration`: one server with a store in CXL memory or DRAM, the simulator's four policies, CosmoFlow's input pipeline reading through it; correct on 877,280 verified objects, decisions equal to the simulator, 12.3 GB/s of hits. Architecture: D007 |
| 5 | End-to-end evaluation | Does CXL caching speed up training? (RQ1, RQ3) | Started 2026-11-17 in reduced form inside `2026-11-17-cxl-cache-integration`: 20 jobs run at the full rate with half of their bytes from the cache where direct BeeGFS on never-read data loses 17%; direct BeeGFS does as well on data read 10 to 95 minutes before. The comparison under a limited cache, a policy, and storage that is slow for the reused data is not run, nor are the 256 and 512 GiB capacities. 2026-11-18 (`2026-11-18-large-working-set-reuse`): the gate for that comparison was tested and not passed at 20 jobs: on the full shared dataset direct BeeGFS does not stall (0.8% waiting, emulated jobs); it begins to at 26 jobs |
| 6 | Extended evaluation | Larger datasets, multi-GPU, concurrent jobs (RQ4) | Not started, conditional |
| 7 | Lookahead and prefetching: characterization and simulation | What does two-epoch lookahead add, when does a prefetch meet its deadline, and what do replacement and prefetching contribute in simulation? (RQ1, RQ2) | First pass done 2026-11-24 in `2026-11-24-two-epoch-lookahead-prefetch`: two-epoch mode in the simulator; a scheduling model with a fitted storage model as a script of that experiment. Open: next-use distances across epoch boundaries as distributions |
| 8 | Lookahead and prefetching in the prototype | Does the joint mechanism work correctly in the running cache? (RQ2) | Done in minimal form 2026-11-24: prefetch path, prefetcher, two-epoch announcement; correct on every check made |
| 9 | Evaluation of the combined mechanism | Does it reduce GPU data stalls and raise training throughput, separately and together? (RQ3) | Small scale done 2026-11-24 (four training jobs): prefetching removes latency-bound waiting, as eight read streams do; no effect of the longer lookahead on waiting. The bandwidth-bound regime: preliminary validation and a three-minute pilot with 40 emulated jobs done 2026-11-24 in `2026-11-24-large-scale-cache-evaluation`; the comparison of five configurations ran on 2026-11-25 (emulated demand, 20 minutes each, one run each): known order 23% above static pinning and 30% above direct BeeGFS in the second ten minutes, prefetching without effect, no cache run steady. Steady state measured on 2026-11-26/27 in `2026-11-25-steady-state-cache-evaluation` (emulated demand, runs of 45 to 60 minutes, common start and staggered arrivals, one run each): known order 22% above static pinning in both series, of which 5.6 points are disk reads per sample and the rest a higher disk rate tied to the read path and that night's storage; arrivals change nothing in steady state. Direct bypass and client-side admission (bypassed and stored misses read by the job's own node) implemented and validated on 2026-12-01 in `2026-12-01-direct-bypass-data-path`, with path measurements: the read path is now the same for direct BeeGFS and every cache policy. The separate steady-state comparison on that path (13.7 TB) was not run and is withdrawn (D012). What follows is in "Refocused roadmap (2026-12-01)" |

## Refocused roadmap (2026-12-01)

Set by the user on 2026-12-01 (decision D012 in [decisions.md](decisions.md)).
Direction, research idea, and the three research questions are unchanged.
Known order stays the policy baseline; no new policy is designed before
simulation has shown what it could gain; the project does not optimize
BeeGFS.

### Next: capacity validation at 256 GiB, then GPU training (2026-12-02, evening; planned, not run)

Decided by the user on 2026-12-02 (D016 in [decisions.md](decisions.md)):
the complementary rule is deferred (D014); known order and asynchronous
prefetching stay; no new replacement policy and no further optimization
of BeeGFS; **capacity validation first** (64 GiB to 256 GiB on the
client-side read path), **then real GPU training**.

Experiment `2026-12-02-capacity-scaling-validation`
([experiments/INDEX.md](experiments/INDEX.md)) is planned and prepared;
**the user approved a hard limit of 6.5 TB on 2026-12-02 at 23:10; the
timed runs have not been made** (that night c28's holding job had under
an hour left, other users were reading 1.65 GB/s from BeeGFS, and 17 of
the 39 listed client nodes were idle; the rehearsal alone ran and
passed).

| | |
|---|---|
| Research question | RQ3 with RQ1 |
| Unresolved hypotheses | capacity scaling in throughput between two measured capacities on one path; the lead of known order over static pinning, open since 2026-11-27; whether the model's bias behind known order at 256 GiB belonged to the old read path; whether the disks deliver less when the storage servers answer more from memory |
| What it adds | the second point of a measured capacity curve, with a direct reference that is steady |
| Smaller alternatives | simulation has answered and is what is tested; static pinning alone answers the capacity and not the policy; without the direct reference the two days share no configuration |

Runs, in this order, 40 emulated jobs, both client options, 256 GiB:
static pinning, known order, a direct reference of 8 minutes. **Run
ends are set by progress, not by a planned time**, from the time series
of `2026-11-25-steady-state-cache-evaluation` **[Observed, old read
path]**: static pinning needed 1.24 TB of BeeGFS reads to come within
2% of its level (a 25-minute run would have reported it 2.2% low), so
it is measured over the ten minutes after it has read 1.6 TB (30 to 37
minutes); known order has its first trough after 1.11 N requests and
then cycles of 0.69 N requests whose means agree within 1%, so it runs
to the end of its second whole cycle (2.56 N requests, 37 to 44
minutes). Each has one conditional extension if a stability check
fails.

Predicted **[Simulated, with an analytical closure for the rate]** at a
disk rate of 0.77 GB/s: static pinning 604 to 607 samples/s (1.27 MB of
disk reads per sample), known order 598 and 590 in its two cycles (1.29
and 1.30 MB), direct 450 to 458 (1.70 MB); against the measured 460 and
463 at 64 GiB.

Budget: 5.2 to 5.5 TB expected (static pinning 2.4 to 2.6, known order
2.2, direct 0.6 to 0.7, preparation 0.05). The earlier estimate of 4.2
TB was too small. Proposed hard limit 6.5 TB (with the two conditional
extensions), or 5.7 TB (without), or 5.0 TB (without the direct
reference).

After it: real GPU training through the cache (priority 4). Not
designed yet.

### State after `2026-12-02-capacity-scaling-runtime-residency` (2026-12-02; hardware at 64 GiB, read times, and a simulated refinement)

The user approved the minimal hardware experiment of the list below
(item 1) inside a read limit of 5.3 TB, with the time of every
client-side BeeGFS read recorded, and asked for a limited refinement of
the complementary rule in simulation (D015). It read 5.25 TB. Outcome
per priority (details in [experiments/INDEX.md](experiments/INDEX.md)):

| Priority | What is now known | What is still open |
|---|---|---|
| 1 Capacity | **[Observed against Simulated]** The first capacity other than 256 GiB, on the equal read path: at **64 GiB** static pinning and known order deliver 460 and 463 of 672 samples/s with 1.62 and 1.68 MB of disk reads per sample (predicted 1.60 and 1.67); the share from the cache (3.7%, 26.2%), the servers' memory share (42.0%, 21.4%), and known order's cycle (6.0 min) were predicted within 0.3 points, 0.6 points, and a minute. **C1 of this roadmap is supported**: at 64 GiB known order's hits spare the disks nothing (3.8% more disk reads per sample than static pinning). The disks delivered nearly the same under direct reads and both policies (0.75 to 0.79 GB/s; known order 4.4% above static pinning, which cancels static pinning's saving in disk reads per sample) | A second capacity on the same read path (256 GiB: the model says 1.27 and 1.33 MB, about 600 and 580 samples/s at this disk rate). A steady direct reference (the direct run of 15 minutes ended while the servers' memory was filling; "1% to 2% for a 64 GiB cache" is an estimate). 512 GiB over two DAX devices |
| 2 Cache management | **[Observed] Negative:** a client cannot tell from a read's time whether the file came from the servers' memory or from disk once the storage is the limit (276 to 367 ms against 478 to 567 ms, overlapping; 3 ms against 34 ms without load); the estimator of the rule of 2026-12-02 cannot be fed from read times. **[Observed, as sums]** the servers keep a file read once for 0.32 to 0.35 of the file count in later reads, as the model has it. **[Simulated] Negative:** the refined rule `exp` is better than the rule in 51 of 60 cells and still fails the consistency criterion in 4 | A signal that works: sums (throughput; reference classes of the jobs' own reads) were found in exploration and are not tested in a closed loop. The unexplained failure of `exp` with 2 jobs. D014 (deferred by the user the same evening) |
| 3 Cross-epoch reuse | nothing new (the simulated rules hold their saving in later epochs with 8 to 40 jobs) | as before |
| 4 End-to-end | nothing new; all of it is emulated demand | as before |

**No complementary rule is proposed for the prototype** (S1 of the
experiment's plan fails for both refinements, and the read outcome the
rule needs is not observable per read).

**Smallest useful hardware experiment now (needs approval; not run;
replanned the same evening with longer runs and a direct reference, see
the section above):**
static pinning (25 minutes) and known order (35 minutes) at **256 GiB**
on the read path of D011, 40 emulated jobs, disk counters on every idle
storage server, the same budget watchdog; **about 4.2 TB**, no direct
run. Research question: RQ3 with RQ1. Unresolved hypotheses: capacity
scaling in throughput between two measured capacities on one path (the
model: about 600 and 580 samples/s against 460 at 64 GiB); the lead of
known order over static pinning that has been open since 2026-11-27
(the model says level or behind, the old-path measurement said +22%);
whether the model's bias behind known order at 256 GiB belonged to the
old read path; whether the disk rate falls as the servers answer more
from memory (a hypothesis from the 64 GiB runs). What it adds: the second point of a measured capacity
curve. Smaller alternatives: static pinning alone (2.2 TB) answers
capacity and not the policy; 128 GiB costs the same traffic for a third
of the predicted effect; simulation has answered and is what is tested.
A steady direct reference would add about 1 TB.

### State after `2026-12-02-complementary-cache-management` (2026-12-02; simulation, and one hardware check without BeeGFS data)

The user asked for the design of a complementary rule in simulation and
for the DRAM against CXL check (D013, decided in part). Outcome per
priority (details in [experiments/INDEX.md](experiments/INDEX.md)):

| Priority | What is now known | What is still open |
|---|---|---|
| 1 Capacity | **[Observed]** A 256 GiB store in CXL memory equals one in DRAM for a client at every load from 1 to 320 requests in flight (hits, client-side admission, both at once; the link binds from 4 requests in flight); the server's copy into the store is up to 47% slower under 320 concurrent admissions and costs 12% to 23% more server CPU. **What CXL memory adds is capacity**; item 3 of the hardware list below is done | Capacities other than 256 GiB on hardware (unchanged); 512 GiB over two DAX devices |
| 2 Cache management | **[Simulated]** "Complementary known order" (known order that does not store a file which the storage servers are expected to hold at its next use; reach learned from the cache's own reads) leaves the disks 4.0%, 7.3%, 12.5%, 14.9% less than the better existing policy at 64 to 512 GiB with 40 jobs, 74% to 95% of the offline reference's saving; robust for 8 to 40 jobs, across epochs, wrong starts, wrong observations, and model changes (6.6% to 20.7% at 256 GiB). **Not consistent**: no gain and up to 3.4% loss with 2 jobs; static pinning is better when the servers' memory holds 0.84 of the dataset. A configured reach is unsafe | Whether the rule's premise holds on real storage (read outcome visible in the read's time under load; the reach); the size of the saving (inside the model's tolerance at 64 and 128 GiB); whether it becomes throughput; decision D014 |
| 3 Cross-epoch reuse | **[Simulated]** the rule's saving holds in epochs 2 and 3 (76% to 97% of the first epoch's with 20 and 40 jobs); with two-epoch lookahead it is 3.7% to 5.6% ahead with 2 jobs in later epochs | as before |
| 4 End-to-end | nothing new | as before |

By the criterion written before the runs (nowhere more than 1% worse
than the better existing policy) the rule is **not proposed for the
prototype**; it stays a class in the experiment's directory, and known
order and static pinning stay the policies (D014; deferred by the user
on 2026-12-02).

**Smallest useful hardware experiment now (needs approval; not run):**
item 1 of the list below (direct BeeGFS, static pinning and known order
at 64 GiB; about 5.3 TB) **with the clients logging the time of every
read they send to BeeGFS**. It tests the capacity prediction and C1 as
before, and, at no extra storage traffic, the rule's premise: the rule's
estimator is replayed over the logged reads of three read patterns and
compared with the read times and with the servers' disk counters. A
256 GiB comparison that includes the rule (about 14 TB with one direct
run) is proposed only after that and after D014.

### State after `2026-12-01-capacity-scaling-reuse-analysis` (2026-12-01, simulation and analysis; no hardware)

The simulation that priority 2 recommended has been done, with the parts
of priorities 1 and 3 that need no hardware. Outcome per priority (details
in [experiments/INDEX.md](experiments/INDEX.md); every number is
**[Simulated]** unless marked):

| Priority | What is now known | What is still open |
|---|---|---|
| 1 Capacity | Static pinning leaves the disks 1.60, 1.49, 1.27, 0.82 MB per 2.90 MB sample at 64, 128, 256, 512 GiB (1.71 without a cache); known order serves 26%, 36%, 50%, 67% of the requests from the cache, which is the capacity formula and the offline optimum of hits, and leaves the disks within about 8% of static pinning at every capacity. **[Analytical]** throughput of 40 jobs: 406 to 475 samples/s at 64 GiB, the full demand at 512 GiB, for disk rates of 0.65 to 0.76 GB/s. CXL memory under a DRAM budget is a gain of capacity, linear for static pinning | All capacities but 256 GiB are predictions. Which policy leaves the disks less (the model is biased behind known order). The disk rate per policy |
| 2 Cache management | A model of the storage servers' memory without a fitted parameter (two lists, as the Linux page cache) passes its validation on eleven windows of two days; the one-list model was the earlier error. Overlap: none for static pinning, 57% to 95% for known order. **The threshold for a complementary policy is passed**: an offline reference leaves the disks 13% and 20% less than the better existing policy at 256 and 512 GiB (8% at 128 GiB, inside the model's error; nothing at 64 GiB) | Whether a rule that runs online gets near the offline reference. No policy has been designed (decision D013 is open) |
| 3 Cross-epoch reuse | One job: no lookahead raises the hits above the capacity share. J jobs: two-epoch lookahead adds about 8 / J points at 256 GiB-equivalent, after epoch boundaries only; full order adds nothing more; with 20 to 40 jobs one-epoch lookahead shows 99% of the next uses that matter. Real traces of 1, 2, 8, 20 jobs agree | Waiting and prefetch timing at an epoch boundary (hit shares only so far). Not worth hardware for many jobs |
| 4 End-to-end | nothing new | as before |

Hypotheses of the next section: **C1 not decided** (the model has known
order 4% to 5% above static pinning at 64 and 128 GiB; with its bias
removed the range is -8% to +2%); **C2 supported** if the model's bias is
the same at 256 and 512 GiB; **C3 supported** (firm at 256 GiB and above).

**Hardware that the analysis cannot replace, smallest first** (needs
approval; the read path of D011; emulated jobs, or 20 GPU jobs among the
40 if nodes are free):

1. **Minimal, about 5.3 TB, 80 minutes**: direct BeeGFS 15 minutes, then
   static pinning and known order at **64 GiB** (30 and 35 minutes). It
   decides C1, tests the capacity prediction for the first time (static
   pinning 1.60 MB of disk reads per sample, 26% more than at 256 GiB),
   and tests the model away from 256 GiB.
   **Done on 2026-12-02** (`2026-12-02-capacity-scaling-runtime-residency`,
   5.25 TB): C1 supported, the predictions held (1.62 MB measured); see
   the state section above.
2. **Recommended, about 14.8 TB, 3 h 40 min**: the same night also direct
   BeeGFS 35 minutes and static pinning and known order at 256 GiB (45
   and 60 minutes): the capacity effect and the policy effect on one read
   path in one night, and whether known order keeps a lead in throughput
   when the read path is equal.
3. Without BeeGFS reads: a 256 GiB store in DRAM against CXL memory
   (pattern-filled, hits and admissions from 20 nodes, 15 minutes).
   **Done on 2026-12-02** (`2026-12-02-complementary-cache-management`):
   equal for a client; see the state section above.
4. Not now: 512 GiB (a store over two DAX ranges does not exist; the 40
   jobs are predicted to stop stalling there, so a policy comparison at
   512 GiB needs more demand).

In every such run: record the storage servers' kernel version and their
workingset counters, which the model's open rules depend on.

### What thirteen experiments have settled, and what they have not

Experiments are those of [experiments/INDEX.md](experiments/INDEX.md), E001
(2026-11-11) to E013 (2026-12-01) in order of date.

| Topic | Settled | By | Not settled |
|---|---|---|---|
| Where a cache can matter | One job with a parallel loader does not wait for this storage. 20 jobs wait 20% to 25% on files never read before, but not on the shared full dataset (0.8%); 40 jobs do (emulated demand). The storage supplies its cold limit (0.66 to 0.86 GB/s) divided by the share of bytes from disk, and its servers' memory holds about 0.4 of the dataset | E005 to E007, E009, E011 (hardware) | GPU training above the storage limit (there are not 40 GPUs of one class) |
| Cross-job reuse and announced order | Jobs can announce their order exactly, two epochs ahead; with it a cache serves 31% to 60% of the bytes at 20% capacity where static pinning serves 18% to 20% (real traces of 2, 8, and 20 jobs; the low end is two jobs of unequal speed) | E002, E003, E005 to E007 (simulation on real traces); E010 (hardware, for the announcement) | Next-use distances across epoch boundaries; any large run that reaches a second epoch |
| The data path | Remote CXL equals remote DRAM (12.3 GB/s, the link); admission has to go through DRAM; since E013 every miss can be read by the job's node, so the read path is the same for all configurations. Since 2026-12-02: a 256 GiB CXL store equals a DRAM store of that size under 1 to 320 requests in flight, reads, writes, and both | E004, E008, E013, and `2026-12-02-complementary-cache-management` (hardware) | A store over two DAX devices (512 GiB); a link faster than the memory |
| The mechanism | Known order, two-epoch lookahead, and prefetching work in the prototype with decisions equal to the simulator; prefetching helps one-stream jobs only and nothing at the storage limit; two-epoch lookahead changed nothing inside an epoch | E008, E010, E011 (hardware) | What two-epoch lookahead is worth at an epoch boundary |
| Policy and training demand | 40 emulated jobs, 256 GiB: known order 22% above static pinning in steady state and 39% to 52% above direct BeeGFS; its share of hits is 49% against 15%, as the capacity formula gives | E011, E012 (hardware, emulated demand) | How much of the 22% belongs to the policy (5.6 points are disk reads saved per sample; the rest was a higher disk rate, of which the old read path explains 4% to 5% in short tests) |
| Cache and storage servers' memory | 93% of what known order serves from CXL beyond static pinning would have come from the storage servers' memory; per sample it saves 5% of the disk reads of static pinning | E009 (simulation), E011, E012 (hardware) | Since 2026-12-02 a rule exists in simulation (complementary known order: 4% to 15% fewer disk reads than the better existing policy at 64 to 512 GiB with 8 to 40 jobs; not with 2). Not settled: the same on real storage, and as throughput |
| Capacity | One capacity (256 GiB) on hardware; three in simulation | E012 | 64, 128, 512 GiB; the relation of capacity, dataset size, and reuse distance to training performance; the value of CXL beyond a DRAM budget |

### Starting point for capacity: what the capacity alone fixes

**[Analytical]** For jobs that read one shared dataset in independent random
orders at equal rates, known order's share of hits h follows from the
capacity as a share c of the files: h + (1 − h) ln(1 − h) = c, and a kept
file stays at most −N ln(1 − h) requests (checked in simulation at c = 0.05,
0.154, 0.30 and on hardware at 256 GiB, 49% measured, on 2026-11-27). Static
pinning serves c. With slots of 3.25 MiB and 524,288 files:

| Capacity | Slots | c | Static pinning | Known order | Longest stay (requests) | Where on c28 |
|---|---|---|---|---|---|---|
| 64 GiB | 20,164 | 0.038 | 3.8% | 26.4% | 0.31 N | `dax1.0` |
| 128 GiB | 40,329 | 0.077 | 7.7% | 36.6% | 0.46 N | `dax1.0` |
| 256 GiB | 80,659 | 0.154 | 15.4% | 50.1% | 0.69 N | `dax1.0` (the range of the earlier runs) |
| 512 GiB | 161,319 | 0.308 | 30.8% | 67.3% | 1.12 N | `dax0.0` and `dax1.0` together (242.5 + 269.5 GiB); the store has to span two ranges, a change of the data plane that does not exist |

The table says what the cache does. It does not say what the disks are
spared, and the steady-state experiment showed that this is the number that
moves throughput. **[Observed]** at 256 GiB, per 2.90 MB sample: static
pinning 0.44 MB from CXL and 1.14 MB from the storage servers' memory (54.5%
from memory in all); known order 1.43 MB from CXL and 0.21 MB from the
servers' memory (56.5%).

**[Hypothesis]**, first-order reasoning with the servers' memory as a store
that keeps the last 0.4 N files read from BeeGFS: known order keeps the
files whose next use is nearest, which are the files the servers' memory
holds anyway, as long as its longest stay is shorter than theirs (about 0.5
N requests). That is the case below roughly 150 GiB. Static pinning's files
never reach the servers' memory, so its hits always add to theirs.

| ID | Statement | Test |
|---|---|---|
| C1 | At 64 and 128 GiB known order saves no more disk reads per sample than static pinning, and may save fewer, although it serves 5 to 7 times as many requests from CXL | simulation with a model of the servers' memory, then one hardware point |
| C2 | The lead of known order in disk reads per sample does not grow with capacity: at 512 GiB both policies leave the disks about 30% of the bytes | the same |
| C3 | A cache that holds what the servers' memory is about to lose, instead of what it holds, could save 5% to 16% of the disk reads per sample of the better of the two policies, more at larger capacity (first-order estimate: 46%, 52%, 61%, 75% of the bytes from memory at the four capacities, against 43%, 47%, 54% to 57%, 70%); optimistic, because a hit from CXL does not renew the copy in the servers' memory | simulation only; no policy is implemented for it |

C1 to C3 are estimates to refute, not results. The same kind of reasoning
predicted the wrong winner before the steady-state runs.

### Priority 1: CXL capacity scaling (RQ3, with RQ1)

| Item | |
|---|---|
| Research question | RQ3: does the cache accelerate training, and what does capacity buy? RQ1 for the relation of capacity, dataset size, and reuse distance |
| Unresolved hypothesis | C1 and C2 above; and whether throughput follows disk reads per sample when the read path is the same for all configurations |
| New knowledge | Everything measured so far is one capacity. Whether 64 GiB is already enough, whether 512 GiB is worth having, and whether the policy matters at all at small capacity are unknown |
| Can something smaller answer it? | **Partly.** The cache's side (hits, admissions, oscillation) follows from the formula and the simulator and needs no hardware. The storage's side needs a model of the servers' memory, which can be fitted to the logs and counters of the runs of 2026-11-25 to 2026-11-27 without a new run (priority 2). Hardware is needed for the points the model cannot be trusted on: at most one capacity besides 256 GiB at first |

Steps: (1) the simulation of priority 2, which predicts disk reads per
sample and throughput at the four capacities for both policies; (2)
**hardware, needs approval**: on the read path of D011, 40 emulated jobs,
direct BeeGFS twice (35 and 15 minutes), static pinning and known order at
256 GiB (45 and 60 minutes), and the same pair at the one capacity where the
simulation's prediction is most at risk (64 or 128 GiB: 35 and 45 minutes).
Expected reads: about 10.6 TB for the 256 GiB part (the estimate of
2026-12-01 for these four runs) and about 5 TB for the second capacity.
The 256 GiB part is also the steady-state comparison on the fair path that
was not run by itself. (3) 512 GiB only if steps 1 and 2 make it worth the
change to the data plane and another 6 to 7 TB.

The value of CXL beyond DRAM: c28 has 755 GiB of DRAM, more than the CXL
memory this project may use, so on this machine DRAM is not short. The
question is put as a budget: a cache server that can give D GiB of DRAM to
the cache gets the row of D in the table, and with C GiB of CXL memory the
row of D + C (64 → 320 GiB: known order 26% → 55% of the requests; 128 → 384
GiB: 37% → 60%), provided a CXL store serves as a DRAM store does. That
provision is measured at small scale (12.3 GB/s both) and is checked once at
256 GiB with a store filled with a pattern (no BeeGFS read), together with
the DRAM run of priority 4.

### Priority 2: reuse-aware cache management next to the storage servers' memory (RQ2)

| Item | |
|---|---|
| Research question | RQ2: how should the cache be managed? |
| Unresolved hypothesis | C3: capacity spent on files the storage servers hold anyway is wasted, and a complementary choice of files would turn more of the capacity into disk reads saved |
| New knowledge | The overlap is measured at one capacity for two policies. How large it is at other capacities, and what the best possible complement would gain, is unknown. Without that number a new policy cannot be justified, and by D012 none is designed before it |
| Can something smaller answer it? | **Yes, entirely: simulation.** No hardware and no BeeGFS read |

**Recommended next experiment** (simulation; name when it starts):

1. A model of the storage servers' memory behind the cache in the
   trace-driven simulator (what it holds as a function of what was read from
   BeeGFS and when). Fitted to the steady state of 2026-11-26/27: the
   servers' memory served 46% to 48% of the BeeGFS reads behind static
   pinning and 14% to 19% behind known order (the two ends differ by how
   the other users' reads, which the counters include, are attributed).
   Checked on runs it was not fitted to: the five 20-minute runs of
   2026-11-25 with their cold starts, and the direct runs (40% to 41%).
   **If the model cannot give both shares within five points of those
   ranges it is not used for prediction**, and capacity is left to
   hardware.
2. With it, for 64, 128, 256, and 512 GiB and both policies: bytes per
   sample from CXL, from the servers' memory, and from disk; the overlap;
   the throughput that the disk supply rule gives. This is the prediction
   that the hardware points of priority 1 test.
3. The gain of the best complement: an offline reference that knows the
   future and the model's state and minimizes disk reads, and the simple
   rule of C3 as a probe, both in the simulator only. **If the reference
   saves less than 5% of the disk reads per sample of the better existing
   policy at every capacity, no new policy is proposed.** If it saves more,
   a design is proposed to the user before anything is built.
4. The same runs give the next-use distances of priority 3.

Cost: CPU time on c28, no storage traffic. The scheduling model of
`2026-11-24-two-epoch-lookahead-prefetch` was wrong about the storage (8%
predicted where 19% was measured); item 1 is the correction that the
roadmap of 2026-11-27 already asked for.

### Priority 3: cross-epoch reuse (RQ1, RQ2)

| Item | |
|---|---|
| Research question | RQ1: what reuse is there across epochs, and what does two-epoch lookahead add? RQ2: what is prefetching across an epoch boundary worth? |
| Unresolved hypothesis | With one-epoch lookahead a job's next uses are invisible for the rest of its epoch's end, so the cache enters the next epoch with content chosen without them, and rebuilds over about N requests; two-epoch lookahead removes that. The reduced share of hits lasts about a J-th of an epoch for J jobs with a common start: much for 2 to 8 jobs, little for 40 (**[Hypothesis]**) |
| New knowledge | No large run has reached a second epoch: at 16.8 samples/s a job's epoch over the full dataset takes 8.7 hours, and the longest runs lasted one. Two-epoch lookahead was only measured inside an epoch (no effect) and at small scale |
| Can something smaller answer it? | **Yes, first by trace analysis and simulation**: next-use distances within and across epoch boundaries on the real traces and on generated multi-epoch workloads (2 to 40 jobs, common and staggered starts), and hit shares with one-epoch and two-epoch lookahead over three epochs. Hardware only if simulation shows more than a few points, and then on a dataset subset whose epoch lasts minutes, with the caveat that such a subset fits into the storage servers' memory |

For one job the capacity bound holds whatever the lookahead (note A1 in
[research_questions.md](research_questions.md)): a hit needs the file kept
across the epoch boundary, and the cache holds at most its capacity then.
Two-epoch lookahead can help one job only through prefetching, which hides
latency and saves no read. The original motivation from shuffled epochs is
therefore a multi-job question here.

### Priority 4: end-to-end evaluation (RQ3)

Planned, in this order, each to be proposed with the four statements when
its turn comes:

1. **GPU training in the contended regime.** There are at most about 26 GPU
   nodes of one class (20 have run together), and the storage binds from
   about 26 jobs. Proposal:
   20 real training jobs and 20 emulated jobs as co-tenants, so that the
   storage sees the demand of 40; throughput and data waiting are taken from
   the real jobs. It costs what an emulated run costs and can replace the
   emulated runs of priority 1, step 2, if GPU nodes are free. It tests
   whether the gain seen with emulated demand reaches a GPU (**not shown so
   far**).
2. **DRAM baseline at equal capacity**: the same server with a 256 GiB store
   in DRAM, one steady-state run of known order; and the comparison under a
   budget (64 or 128 GiB of DRAM alone against DRAM plus CXL).
3. **Capacity expansion**: 512 GiB, see priority 1, step 3.
4. **Other workloads**: MLPerf Storage 3D U-Net was named as the alternative
   on 2026-11-16; whether its data and a loader exist here has to be checked
   before anything is planned.
5. Baselines still missing at scale: prefetching without known-order
   replacement, and prefetching away from the storage limit. Low priority:
   prefetching added nothing at the limit and a loader with more read
   streams does the same away from it.

### What is not planned

- A rerun of static pinning against known order at 256 GiB by itself.
- Work on why the static runs of 2026-11-26/27 drew less from the disks.
- Any change of BeeGFS settings, of the client, or of the storage servers.
- A new replacement policy, or a policy that looks at the storage servers'
  state, before priority 2 has given its bound.

## Phase 1: Workload Characterization

Goal: analyze CosmoFlow access patterns, data reuse, storage bandwidth, and GPU
data stalls.

Work items:

- Record which CosmoFlow implementation, commit, and dataset version are used.
  Locate the scripts and raw data behind the historical c33 numbers and record
  their provenance.
- Capture a file-level access trace over at least three epochs (file, bytes,
  time, epoch). Recompute the reuse-distance distribution from it.
- Measure the data consumption rate of training and the time the training loop
  waits for data.
- Measure BeeGFS read bandwidth on c28 as a function of read parallelism, for
  files of the dataset's size.
- Measure the upper bound of any cache: the same input pipeline reading from
  memory (for example a tmpfs copy of a dataset subset) versus from BeeGFS.

Decision gate: if data loading keeps up with training from BeeGFS in every
configuration of interest, caching cannot speed up that configuration. Either
identify configurations where storage is the bottleneck (see note A2 in
[research_questions.md](research_questions.md)) or revise the research
questions.

## Phase 2: Cache Policy Baselines

Goal: compare LRU, static pinned, and future-aware policies using trace replay
and realistic capacity constraints.

Work items:

- Trace-driven simulator (see [simulator/README.md](../simulator/README.md)).
- Policies: no cache, LRU, static pinned caching with bypass, future-aware
  replacement, offline oracle bound.
- Sweep cache capacity as a fraction of dataset size.
- Metrics: storage reads and bytes per epoch, hit ratio per epoch.
- Check analytical note A1: static pinning and the offline bound should match
  for single-job once-per-epoch traces.

Decision gate: if static pinning matches the offline bound for the workloads of
interest, do not build replacement machinery for them. Look for settings where
the bound does not hold (shared datasets, concurrent jobs) before investing in
policy design.

All Phase 2 output is simulation and must be labeled as such.

## Phase 3: Storage and CXL Measurements

Goal: measure actual BeeGFS and CXL cache-path behavior.

Work items:

- BeeGFS and local NVMe read behavior under the access pattern of the workload.
- CXL read and write bandwidth and latency compared with DRAM on c28.
- Cost of moving data between CXL memory and DRAM, single and concurrent.
- Cache lookup overhead once a prototype design exists.

Prerequisite: an agreed way to use CXL memory on c28. Since 2026-11-11 the
devdax devices `dax0.0` and `dax1.0` can be opened by this user, and per the
user nobody else uses them. They have no file system. `dax2.0` is root-only and
in use by a famfs mount ([hardware/c28.md](../hardware/c28.md)). Writing to a
DAX device happens only within an agreed experiment plan; any configuration
change needs explicit approval.

## Phase 4: Minimal CXL Cache Prototype

Goal: integrate a basic cache with the training data-loading path.

Work items:

- Start with the simplest design that Phase 2 and Phase 3 support.
- Verify correctness first: data served from the cache is byte-identical to
  data read from storage.
- Collect cache statistics (hits, misses, bytes, population time).

Done on 2026-11-17 ([system/](../system/README.md), decision D007 in
[decisions.md](decisions.md), experiment `2026-11-17-cxl-cache-integration`):
a C data plane derived from the data-path benchmark, a Python control plane
that calls the simulator's policy classes, a Mercury client, and an input
pipeline `cache` in the training harness. Byte-identical data, decisions
equal to the simulator, statistics per run. Open in the prototype:
variable-size allocation, persistence, more than one reader of BeeGFS for
misses.

## Phase 5: End-to-End Evaluation

Goal: compare BeeGFS-only, prefetching, DRAM caching, and CXL caching under
controlled resource budgets.

Work items:

- Configurations: BeeGFS only, BeeGFS with prefetching, DRAM cache, CXL cache.
- Controlled budgets: DRAM available to the job, cache capacity, I/O threads.
- Metrics: epoch time, training throughput, data-wait time, storage bytes read.
- Repeated runs with reported variance, fixed and recorded seeds.

First results (2026-11-17, `2026-11-17-cxl-cache-integration`, reduced scale,
single runs): direct BeeGFS, the cache with its store in CXL memory, and the
cache with a DRAM store were compared with 20 jobs; prefetching beyond the
jobs' own read streams was not a separate configuration. What is still to
do, in this order:

1. Done 2026-11-18 (`2026-11-18-large-working-set-reuse`): the storage
   supplies its cold ceiling (0.66 to 0.86 GB/s) divided by the share of
   bytes that comes from disk; 20 jobs stall only above a cold share of 0.7
   to 0.85; on the full shared dataset the share settles at 0.6 and the
   jobs do not wait. The run of item 2 would show no difference at 20 jobs.
2. The comparison this phase is about therefore needs demand above the
   storage limit, which starts at about 26 jobs of this GPU class, the
   number of suitable nodes that exist. Next step, not yet agreed: the read
   side of 32 to 40 jobs emulated with the paced loader (no GPU), direct
   BeeGFS against static pinning and known order through the cache with 256
   GiB of CXL memory, with the storage servers' disk counters; 9 to 10 TB of
   BeeGFS reads and 2.5 hours of 14 to 20 nodes. In the prototype all
   misses pass through one BeeGFS client (the server machine); whether
   that carries 1 to 1.7 GB/s has to be checked first. The question is no longer
   only whether a cache removes the stall but whether known order leaves
   the disks less to do than static pinning when the servers' own memory is
   in the path (simulated: no, unless that memory is small).
3. Real training at the largest job count the cluster allows, if item 2
   shows a difference worth confirming. Repeated runs with variance.

Open issue: the A100 (c33) and the CXL memory (c28) are in different machines.
An integrated end-to-end measurement has to run on one machine. How to obtain
one (training on the c28 GPU, a data-loading-only harness with emulated GPU
consumption, or different hardware) is undecided and must be stated clearly in
any result.

## Phase 6: Extended Evaluation

Goal: study larger datasets, multiple GPU ranks, and concurrent workloads, if
justified by prior results.

Only started when Phases 1-5 show a benefit worth extending, or show that the
interesting regime is the shared or larger-than-cache one.

## Extension: two-epoch lookahead and asynchronous prefetching

Added on 2026-11-24 with the refined research idea
([research_idea.md](research_idea.md), sections 4 and 9; decision D009).
Nothing below has been run or implemented. Experiments get their dated
names when they start.

What the measurements so far fix for these phases:

- Prefetching can only be judged where jobs wait. Jobs waited in two kinds
  of configuration: with one or two read streams per job while the storage
  was below its limit (latency), and from about 26 jobs of the available GPU
  class on (bandwidth). With 20 jobs and eight streams on reused data they
  do not wait.
- The storage's supply follows a measured rule (cold limit of 0.66 to 0.86
  GB/s divided by the share of bytes from disk), and its servers keep the
  last minutes of what they read. A simulation of prefetching has to
  contain both.
- The strong baselines are static pinning, a loader with enough read
  streams of its own, and prefetching without reuse-aware replacement.

State after `2026-11-24-two-epoch-lookahead-prefetch` (same day): phases 7
and 8 were carried out in a first form and phase 9 at small scale. What is
left of the lists below: the distributions of item 1 of phase 7; in phase
9 the bandwidth-bound regime on hardware, the configuration "prefetching
with static pinning", jobs with eight streams behind the prefetching cache,
a DRAM store, repetitions, and disk counters on the storage servers. The
results do not make a larger run of prefetching by itself worthwhile: its
benefit is the one a loader with more read streams also gets, and under a
bandwidth deficit the model shows none. Next, in this order: (a) decide
which case prefetching is for (a job that cannot raise its own read
parallelism) and measure that case with a consumer faster than these GPUs;
(b) take decompression out of the read stream of the cache pipeline and
repeat the one-stream run without prefetching; (c) limit the share of the
capacity that prefetched files hold and measure the storage reads again;
(d) with the user's approval, the bandwidth-bound comparison of 2026-11-18
with prefetching as one more configuration.

State after the preliminary validation and pilot of
`2026-11-24-large-scale-cache-evaluation` (evening of the same day): item
(d) is prepared and not run. Done: the cache is correct with the full
catalog and a 256 GiB store; the miss path through the server machine
carries the load; 40 emulated jobs stall on cold storage (53% waiting); a
three-minute pilot of the cache at that demand; three corrections to the
server and the prefetcher. Found on the way and to be respected by the
comparison: (1) consecutive configurations must not replay the same
request sequences, because the storage servers still hold the earlier
run's files; a new seed base per configuration is proposed; (2) disk
counters on the storage servers are needed to say what the disks read, and
need a free CPU there; (3) the known-order policy stalls the manager for
4.6 to 4.8 s every 131,072 requests at this scale, and 40 jobs need 40 s to
start; (4) the server, as one BeeGFS client, gets a smaller share of a
saturated storage than direct clients while other users read. Proposed
comparison: 40 emulated jobs, direct BeeGFS, static pinning, known order,
known order with two-epoch prefetching, and direct BeeGFS again, 20 minutes
each; at most 9.8 TB of BeeGFS reads, 6 to 7 expected. It needs the user's
approval.

State after the second part of the same experiment (2026-11-24, 20:42 to
21:47; the user's second task sheet): the comparison is specified by the
user (the five runs above, 20 minutes each, two windows of 10 minutes,
other seeds of the same kind per configuration, storage state and
background load recorded per configuration, stop if the first direct run
waits less than 10% in its second window) and **still not run**. Done
before it: item (3) is fixed for the periodic pass (0.07 to 0.09 s, same
decisions; the start-up is unchanged); the cache client works on nodes
with several RDMA devices; 40 jobs start and run through the comparison's
scripts; the other users' reads are measured per user; scripts for the
series, the storage monitors, the probe of the storage state, and the
analysis exist and were rehearsed with four jobs. Open: disk counters need
a Slurm job on each storage server, and Slurm allocates whole nodes, so
the servers must be free of other users' jobs (none was until 22:02 on
2026-11-24; the others are expected on 2026-11-25). Expected and to be respected when the result is
read: in 20 minutes known order is still building up its reuse (simulated
hit share 1 − exp(−n/N)), so the second window is not a steady state;
getting past the first peak would take 35 to 45 minutes per run at the
rates seen. Budget: at most 9.8 TB, 5 to 6.5 expected. Approved by the
user on 2026-11-24 with runs of 20 minutes; queued to start by itself
when the storage servers' monitors run.

State after the main comparison (2026-11-25, 14:46 to 16:39): the five
runs are done, with disk counters on five of seven storage servers and
6.46 TB read from BeeGFS. Results in the index and in
`research_questions.md` (RQ3). What it leaves to do, in this order:
(1) the steady state of static pinning and known order: at least 40 to 45
minutes each, or a start that does not put all jobs on an empty cache at
once; about 2.7 and 2.3 TB at the measured rates; needs the user's
approval; (2) jobs that arrive one after another, the normal case, in
which the cold-start peak and fall of known order should not occur
(**[Hypothesis]**); (3) the same demand from GPU training, which needs
40 GPUs or a smaller configuration at the same ratio of demand to disk
supply; (4) the baselines not run at this scale (a DRAM cache of the same
size, prefetching without known-order replacement). For any such run:
start the first measured configuration on storage that an unmeasured run
has warmed (the first direct run was 12% below its repeat), keep the
repeated direct run, and judge steadiness per minute, not per half
window.

Item (1) and (2) are experiment `2026-11-25-steady-state-cache-evaluation`
(prepared on 2026-11-25: steady-state criteria per minute, simulations
with the existing scheduling model, and a plan of two series; the model
expected static pinning 7% above known order in steady state and no
effect of the arrivals).

State after its hardware runs (2026-11-26, 21:24 to 2026-11-27, 02:09;
approved by the user on 2026-11-26; 15.4 TB of BeeGFS reads; common
start: direct 35 min, static pinning 45, known order 60, direct 15; one
job every 30 s: static pinning and known order, 50 min each): items (1)
and (2) are done with emulated demand. Known order is 22% above static
pinning in steady state in both series; staggered arrivals change
neither level by more than 1%. Results in the index and in
`research_questions.md` (RQ3). What it leaves to do, in this order:
(1) **take the read path out of the comparison of the two policies**: in
the prototype every miss is read by the cache server through one BeeGFS
client (12 connections per storage server), which held the static runs
at the slowest storage servers; with the bypassed requests read by the
job's own node (a change of the read path, no change of any decision)
static pinning, known order, and direct BeeGFS are to be measured again,
with a monitor on every storage server that is free and, if it can be
arranged, on a night without compute jobs on the storage servers; about
8 TB; needs the user's approval; (2) before any change of the
replacement rule, correct the storage side of the scheduling model (the
servers' memory behind known order serves 19%, not 8%; the disk rate is
not one number) and only then use it to ask whether a rule that takes
the storage servers' memory into account keeps more of its hits as disk
reads saved (**[Hypothesis]**; simulation only); (3) GPU training at this
scale, as before; (4) the baselines not run at this scale (a DRAM cache
of the same size, prefetching without known-order replacement, and
prefetching away from the storage limit). For any such run: keep two
direct runs per series as the margin (they differed by 9.2% within one
night), read the busy worker threads per storage server and not only the
queue, and state the level of an oscillating run over whole periods.

State after the preliminary part of `2026-12-01-direct-bypass-data-path`
(2026-12-01, 16:50 to 17:45; 0.99 TB of BeeGFS reads): item (1) of the
list above is half done. Direct bypass exists in the prototype
([decisions.md](decisions.md), D010), changes no decision, and is
validated (data, sample order, decisions, 40 emulated jobs). Measured on
cold files with 320 requests in flight: client-side bypass equals direct
BeeGFS (0.78 GB/s); the centralized path gives its reads 4% to 5% less,
with the slowest storage server held at 12 of 24 worker threads, and the
other users get the difference. That is less than the difference in
disk rate between the two policies on 2026-11-26/27, so the path alone
does not explain that difference in these short tests. What is left, in
this order: (a) **decision of the user**: read stored misses on the
job's node as well (recommended; with direct bypass alone known order
still sends 69% of its misses through the server machine, and such
requests waited 7.5 times as long as direct ones in a mix), about 0.2 TB
for its validation; (b) **the main comparison, which needs approval**:
direct BeeGFS 35 min, static pinning centralized 45, static pinning with
direct bypass 45, known order with direct bypass 60, direct BeeGFS 15;
13.7 TB expected, at most 18.5; 3 h 40 min; without the centralized
static run 10.6 TB; plus 3.3 TB for known order with client-side
admission if (a) is done; monitors on every idle storage server, c12
first; the harness started once on every node before the first run
(importing TensorFlow on cold nodes delayed a run by 94 s). Items (2) to
(4) of the list above are unchanged.

State after the second part of `2026-12-01-direct-bypass-data-path`
(2026-12-01, 20:43 to 21:10; 0.19 TB of BeeGFS reads): item (a) is done
(client-side admission, D011): with it and direct bypass no miss is read
by the cache server, a stored miss waits as long as a direct read in a
cold mix, and an admission costs 0.34 ms at the workload's rate. Item (b)
was **not run and is withdrawn as a separate experiment** (D012). What
follows is in the section "Refocused roadmap (2026-12-01)" above.

### Phase 7: characterization and simulation (RQ1, RQ2)

1. **What two-epoch lookahead adds** (trace analysis, no hardware). On the
   four real traces and on generated full-dataset workloads: next-use
   distance in accesses and in time, within an epoch and across its end;
   the share of next uses that only two-epoch lookahead makes visible; for
   every access the time between becoming visible and happening, under
   current-epoch and under two-epoch announcement, against the measured
   time of a fetch (tens of milliseconds for one reader on idle storage, up
   to seconds per file when 160 streams read cold data).
2. **The combined mechanism in simulation.** Needs additions to the
   simulator that do not exist: a two-epoch lookahead mode, time in the
   replay, a storage model with the measured supply rule, and a prefetcher
   with a limited number of concurrent fetches. Configurations: static
   pinning and known-order replacement (current epoch, two epochs), each
   without and with prefetching, and an offline reference that knows the
   true times. Per configuration: estimated waiting, prefetches complete in
   time, late, and unused, bytes read from storage for misses and for
   prefetching, bytes admitted. Workloads: the real traces; jobs with few
   read streams; more jobs than the storage can serve; several epochs over a
   working set larger than the cache; staggered jobs. A simulation with a
   storage model is an estimate of time, not a measurement, and is labelled
   so.

### Phase 8: the mechanism in the prototype (RQ2)

- Announcement of two epochs in the client and the harness; a prefetch
  queue in the control plane; fetches through the existing path (storage
  read into DRAM, CPU copy into CXL memory); one ranking for admission,
  eviction, and prefetching; counters for prefetches in time, late, and
  unused.
- Checks as for the prototype in `2026-11-17-cxl-cache-integration`: data
  equal to the files, decisions equal to the simulator given the same
  announcements, no file evicted while a transfer or a pending use depends
  on it, small scale first.
- The existing known-order rule is kept; changes to it need a measured
  reason.
- A DAX device and byte range have to be agreed for the experiment that
  runs it.

### Phase 9: evaluation, separately and together (RQ3)

| Regime | Configuration that shows it (measured without a cache) | Expectation, to be written as a hypothesis before the run |
|---|---|---|
| Latency-bound | 20 jobs with two read streams each (25% waiting); 8 jobs with one stream (41.5%) | Prefetching can remove the wait; so can more streams in the job |
| Bandwidth-bound | 26 jobs (3% waiting) is the onset; beyond it only emulated jobs (32 to 40) | Prefetching does not help beyond what reuse from the cache saves |
| Epoch boundaries and uneven demand | Several epochs over a working set larger than the cache; staggered jobs | Two-epoch lookahead lets the cache fetch a job's first files of the next epoch in time |

Configurations in each regime: direct BeeGFS with the job's own streams;
direct BeeGFS with eight streams; through the cache with static pinning;
known-order replacement alone; prefetching alone (with static pinning);
both together; a DRAM store of the same size where practical. Measures: GPU
data waiting and training throughput first; then prefetches in time, late,
and unused; bytes read from BeeGFS for misses and for prefetching; disk
reads on the storage servers; Mercury traffic; bytes admitted into CXL
memory; CPU. Repetitions with variance for the central comparisons.

This phase contains the comparison left open on 2026-11-18 (static pinning
against known order at 32 to 40 emulated jobs, with the storage servers'
memory in the path). It reads terabytes from shared storage and needs the
user's approval, as before. In the prototype every miss and every prefetch
is read by the server machine, one BeeGFS client; what that path carries
has to be measured first.

### The non-evictable famfs mode (separate, conditional)

The CXL tier of the earlier FitCache code never frees what it stores. For
such a store the comparison is between filling it at first open, as that
code does, and filling it in announced order ahead of first use. It is
planned and reported apart from the evictable cache. This project has no
famfs mount it may use (`/mnt/famfs/dax2.0` is off limits), so whether and
where this is run is the user's decision.

## Outcome of Phase 1 and the next step

`2026-11-11-training-io-characterization` was planned and never run. Its
parts were carried out on 2026-11-16 within
`2026-11-16-workload-io-validation` ([experiments/INDEX.md](experiments/INDEX.md)):
the supply rate of the real input pipeline from first-read BeeGFS, re-read
BeeGFS, and host memory, the compute-only rate, and data-wait time in
instrumented training on c28.

Result at the decision gate: data loading keeps up with training from cold
BeeGFS for one job with a parallel reader on the available GPUs. The gate asks
to identify configurations where storage is the bottleneck. They are
identified analytically: summed demand above the shared first-read supply
(about 255 samples/s), which is about 15 concurrent jobs on RTX 4060 Ti cards
or four A100-class GPUs, on a dataset the storage servers cannot hold. How
the evaluation should reach that regime is proposed in
[decisions.md](decisions.md), D006, and waits for the user's decision.

`2026-11-16-loader-gpu-scaling` then measured the space between the
sequential reader and the parallel one, and up to eight real concurrent
jobs: only single-stream jobs wait for storage, and eight jobs use half of
the shared first-read supply. It names three candidate configurations for
Phase 4 and Phase 5 (one read stream per job; eight such jobs; the baseline
reader as comparison).

Small follow-ups that need no cache: the residency probes on a quiet day
(about 2 GB of reads) and an instrumented run on the A100 node when it is
free (after 2026-11-21).

`2026-11-17-multi-gpu-io-saturation` ran the test of the estimated storage
limit, on the user's request: 7 to 20 real concurrent jobs. Jobs with two
read streams wait from about 12 jobs on; jobs with eight streams do not wait
at 15 jobs and wait 20% of the time at 20, where the shared first-read
supply (0.76 GB/s to the jobs) is below the demand (0.95 GB/s). Memory
restores the full rate everywhere. Phase 4 and Phase 5 therefore have a
real-training configuration in which a cache can matter against a
well-configured loader: 20 jobs, with a headroom of 1.24 times. Open
follow-ups: a repetition of the 15-job and 20-job runs with two streams (78
GB of first reads), and 20 jobs on one shared dataset over a longer time,
to see how much of the demand the storage servers' memory absorbs by itself.

