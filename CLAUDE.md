# CLAUDE.md

Persistent working instructions for Claude sessions in this repository.

## Project

PhD systems research on **CXL-based training data caching**: using CXL memory
as a large-capacity cache for training data to reduce storage I/O and improve
end-to-end training performance. Initial workload: CosmoFlow.

Current state: the hardware and workload have been audited, a minimal cache
policy simulator exists (`simulator/cachesim.py`, `simulator/crossjob.py`),
and two simulation experiments (`2026-11-12-cache-policy-replay`,
`2026-11-12-cross-job-known-order`) have been run. A data-path benchmark
exists (`benchmarks/remote_cache/`), and one hardware experiment
(`2026-11-12-remote-cxl-data-path`, done 2026-11-15) has measured the remote
cache data path: direct BeeGFS, remote DRAM, and remote CXL through Mercury,
admission, concurrent reads and writes, and an I/O replay. A training I/O
harness exists (`benchmarks/train_io/`), and experiment
`2026-11-16-workload-io-validation` measured CosmoFlow training and its input
pipeline on c28 from BeeGFS and from host memory, storage residency, and a
two-job trace. Experiment `2026-11-16-loader-gpu-scaling` measured training
against the number of read streams and of concurrent jobs (up to eight GPU
nodes). Experiment `2026-11-17-multi-gpu-io-saturation` measured 7 to 20
concurrent training jobs and found where shared BeeGFS limits them (about 12
jobs with two read streams per job, 16 to 17 with eight). A minimal cache
prototype exists (`system/`): one server with its store in CXL memory or
DRAM, the simulator's policies, and the harness's input pipeline `cache`.
Experiment `2026-11-17-cxl-cache-integration` validated it (data, decisions,
DRAM against CXL) and ran the first training jobs through it, 20 at a time,
in reduced form; the full-dataset evaluation with 256 and 512 GiB caches has
not been run. Experiment `2026-11-18-large-working-set-reuse` measured how
the storage serves reused data to many readers (cold limit divided by the
share of bytes from disk; one thread's latency does not show it) and found
that 20 jobs on the full shared dataset do not wait for direct BeeGFS, so a
cache comparison there needs more demand than 20 jobs; it was not run.
Experiment `2026-11-24-large-scale-cache-evaluation` did the preliminary
validation and a pilot for that comparison with 40 emulated jobs (real
input pipeline, paced consumer, no GPU): the cache is correct with the
full catalog and a 256 GiB store, 40 jobs stall on cold storage, and an
empty cache is behind direct BeeGFS in its first three minutes. Its
second part (evening of 2026-11-24) made the fixes the comparison needs
(the known-order policy's periodic re-keying computed with arrays, same
decisions; the cache client on nodes with several RDMA devices). Its main
comparison ran on 2026-11-25 (five runs of 20 minutes, one each, disk
counters on five of seven storage servers; summary section 14): in the
second ten minutes known order delivered 23% more than static pinning and
30% more than direct BeeGFS, prefetching added nothing, and half of what
known order saves in BeeGFS requests was already being served by the
storage servers' memory. No cache run reached a steady state there. All
of it is emulated demand, not GPU training. Disk counters need a Slurm
job on each storage server, and Slurm gives it the whole node. Experiment
`2026-11-25-steady-state-cache-evaluation` is the follow-up; its hardware
runs were approved by the user and ran on 2026-11-26/27 (series A, common
start; series B, one job every 30 s; 15.4 TB of BeeGFS reads; one run per
configuration and series): **in steady state known order delivered 22%
more than static pinning in both series** (603 and 608 against 493 and
497 of 672 samples/s; direct BeeGFS 398 and 435, margin 9.2%), and
staggered arrivals change neither level. **Only 5.6 points of the 22 are
disk reads saved per sample; the rest is a higher disk rate in the
known-order runs, tied to the read path of the prototype (all misses
through one BeeGFS client, 12 connections per storage server) and to
storage servers that carried another user's compute jobs that night. The
lead that belongs to the policy is between 6% and 22% and is open**; the
next run that would settle it (bypassed requests read by the job's own
node; about 8 TB) needs the user's approval. The scheduling model
predicted the wrong winner: use it for what the cache does, not for
which policy is faster on this storage. Known order is steady only in
the means over its oscillation period (0.69 N requests). Since
2026-12-01 the prototype has **direct bypass** (a request the cache
neither serves nor stores is read by the job's own node; client option,
the centralized path stays the default; decision D010). Experiment
`2026-12-01-direct-bypass-data-path` validated it (decisions, bytes,
sample order, 40 emulated jobs) and measured the paths on cold files
with request generators: client-side bypass equals direct BeeGFS (0.78
GB/s at 320 requests in flight), the centralized path gives its reads 4%
to 5% less with the slowest storage server held at 12 of 24 worker
threads, far less than the difference in disk rate seen on
2026-11-26/27, so the path alone does not explain that difference in
short cold tests. With direct bypass alone known order's stored misses
(69% of its misses) still went through c28 and waited 7.5 times as long
as direct reads in a mix. Since the evening of 2026-12-01 the prototype
also has **client-side admission** (the job's node reads a stored miss
and sends the bytes to the cache server; decision D011), validated in
the same experiment (0.19 TB): no decision changes, 0.34 ms per stored
file at the workload's rate, and in a cold mix a stored miss waits as
long as a direct read. **With both client options no miss is read by
c28, and the read path is the same for direct BeeGFS and every cache
policy; use both in every comparison of policies.** No steady state has
been run on that path. The main comparison proposed that afternoon (13.7
TB) **was not run and is withdrawn** (decision D012). The libraries are
in `tmp/build/cxlcache-e013b`; server and clients must come from the
same build.

**Roadmap, refocused by the user on 2026-12-01** (D012;
`docs/experiment_plan.md`, "Refocused roadmap (2026-12-01)"; status of
the questions in `docs/research_questions.md`): (1) CXL capacity scaling
(64, 128, 256, 512 GiB; 512 needs `dax0.0` and `dax1.0` together and a
store over two ranges, which does not exist); (2) cache management next
to the storage servers' memory: the overlap, and the gain of a
complementary choice of files, **by simulation; known order stays the
baseline and no new policy is designed before simulation has shown its
gain**; (3) cross-epoch reuse (no large run has reached a second epoch);
(4) end-to-end evaluation (GPU training, DRAM baseline, other
workloads). Do not turn the project into BeeGFS optimization, and do
not rerun the 256 GiB comparison by itself.

**Experiment `2026-12-01-capacity-scaling-reuse-analysis`** (2026-12-01;
simulation and analysis of existing measurements, **no hardware**; its
directory has the scripts: a model of the storage servers' file cache,
`pcmodel.py`, and capacity, complement, and cross-epoch simulations) did
the parts of (1) to (3) that need no hardware. **All of it is simulated
or analytical; only 256 GiB has measurements.** (a) The storage servers'
memory behaves as the two lists of the Linux page cache (0.418 of the
dataset); a model of it with no fitted parameter passed a validation on
eleven measured windows; a one-list (LRU) model is wrong behind known
order; the model is always 2.4 to 9.5 points low behind known order.
(b) Capacity is what spares the disks: static pinning 1.60, 1.49, 1.27,
0.82 MB of disk reads per 2.90 MB sample at 64, 128, 256, 512 GiB; known
order serves 26%, 36%, 50%, 67% of the requests (the offline optimum of
hits) and stays within about 8% of static pinning in disk reads at every
capacity; the model cannot say which is lower. Throughput is disk rate
over disk reads per sample, and the disk rate per policy is not
modelled. (c) An offline reference that keeps what the servers' memory
will not hold spares the disks 13% and 20% more at 256 and 512 GiB: the
threshold for a complementary policy is passed, and on 2026-12-02 the user
asked for the rule in simulation (next paragraph; D013 decided in part).
(d) Lookahead: one job gains nothing from any lookahead; J jobs gain
about 8 / J points from a second epoch, nothing from more. (e) Proposed
hardware, **needs approval**: static pinning and known order at 64 GiB
with one direct run (about 5.3 TB), or that with the 256 GiB pair in the
same night (about 14.8 TB).

**Experiment `2026-12-02-complementary-cache-management`** (2026-12-02;
its directory has the rule, `complementary.py`, a subclass of the
simulator's `KnownOrder` that is **not** in the tracked code, and the
driver `sim.py`). **Part A is simulation only.** "Complementary known
order" is known order with one test at admission: a file is not stored
if the storage servers are expected to hold it at its next use; the
expectation uses the cache's own count of BeeGFS reads and a reach
learned from whether its reads are answered from memory or from disk
(nothing about the servers' state is given to it). With 40 jobs it
leaves the disks 4.0%, 7.3%, 12.5%, 14.9% less than the better existing
policy at 64, 128, 256, 512 GiB (74% to 95% of the offline reference's
saving), with 8 to 40 jobs in every epoch, and robustly to wrong starts,
30% wrong observations, and model changes (6.6% to 20.7% at 256 GiB).
**It is not consistent: with 2 jobs it gains nothing and is up to 3.4%
worse; with a servers' memory of 0.84 of the dataset static pinning is
better; a configured reach is unsafe.** The criterion written before
the runs is not met, so **the rule is not proposed for the prototype;
known order and static pinning stay the policies; D014 was the user's
open decision and is deferred since 2026-12-02 (evening)**. The size of
the saving is
not established (inside the model's tolerance at 64 and 128 GiB), nor
its effect on throughput. **Part B is hardware without BeeGFS data**
(pattern files in the clients' memory, request generators): a 256 GiB
store in CXL memory equals one in DRAM for a client (hits 12.35 GB/s,
client-side admission 12.34 GB/s, both at once, 1 to 320 requests in
flight, every verified byte right); only the server's copy into the
store (up to 47% slower under 320 concurrent admissions) and the server
CPU while admitting (12% to 23% more) differ. **What CXL memory gives
this cache is capacity.** The hardware it proposed (the 64 GiB capacity
test with the clients logging the time of every BeeGFS read) was
approved and run the same day (next paragraph).

**Experiment `2026-12-02-capacity-scaling-runtime-residency`**
(2026-12-02, afternoon; approved by the user inside a hard limit of 5.3
TB of BeeGFS reads, 5.25 TB read; decision D015; its directory has the
series script with a **budget watchdog** that ends a run through the
harness's `--stop-file`, the probe, the analysis scripts, and the two
refined rules, which are **not** in the tracked code). **Part 1,
hardware, 40 emulated jobs, one run each, disk counters on 4 of 7
storage servers:** at **64 GiB on the equal read path static pinning and
known order deliver the same** (460 and 463 of 672 samples/s; 1.62 and
1.68 MB of disk reads per sample), and **the capacity model of
2026-12-01 predicted it before the runs** (hit shares 3.7% and 26.2%,
servers' memory share 42.0% and 21.4%, disk reads per sample, known
order's 6-minute cycle: within 0.3 points, 0.6 points, 0.02 MB, a
minute). The disks delivered nearly the same under direct reads and
both policies (0.75 to 0.79 GB/s); the 16% difference of 2026-11-26/27
shrank to 4.4%, known order again the higher, **which cancelled static
pinning's 3.7% saving in disk reads per sample** (hypothesis: requests
answered from the servers' memory hold worker threads; fewer disk reads
per sample is still not more throughput by itself). The direct run (15 minutes, 344 samples/s) ended while
the servers' memory was filling and is **not** a steady reference: that
a 64 GiB cache buys 1% to 2% is an analytical estimate. **A direct
reference has to start on servers whose memory already holds the
dataset** (place it after a cache run). **Part 2, hardware, negative:**
under load the time of a read does not show whether the file came from
the servers' memory or from disk (276 to 367 ms against 478 to 567 ms,
overlapping; 3 ms against 34 ms without load; knowing the servers'
queues does not help); the estimator of the complementary rule returns
whatever the threshold makes it return. Sums carry the information
(the share from throughput alone; reference classes of the jobs' own
reads), found in exploration, not tested in a closed loop. The servers
keep a file read once for 0.32 to 0.35 of the file count in later
reads, as the model has it. **Part 3, simulation, negative:** the
refined rule `exp` is better than the rule of 2026-12-02 in 51 of 60
cells and still fails its consistency criterion in 4. **No complementary
rule is proposed for the prototype.** Read times are not to be used as a
residency signal.

**Decisions of the user, 2026-12-02 (evening; D014, D016):** the
complementary rule is **deferred** (not implemented at this stage);
known order and asynchronous prefetching stay; **no new replacement
policy and no further optimization of BeeGFS**; next is **capacity
validation** (64 GiB to 256 GiB on the client-side read path), **then
real GPU training**.

**Experiment `2026-12-02-capacity-scaling-validation`** (task sheet
"E017") is **planned, prepared, and approved by the user (2026-12-02,
23:10: hard limit 6.5 TB, preparation, validation, and conditional
extensions included); its timed runs have NOT been made.** Its directory
has the plan with hypotheses V1 to V8, the predictions (`predict.py`:
the policy classes and the model of the servers' memory with the jobs'
rate set by an assumed disk rate; **simulation with an analytical
closure**, 2% to 6% high in samples/s on the measured 64 GiB series),
and the series script, in which **run ends are set by progress, not by
a planned time** (`controller.sh`, tested offline only). From the time
series of 2026-11-26/27 **[Observed, old read path]**: static pinning
comes within 2% of its level only after about 1.2 to 1.3 TB of BeeGFS
reads (the servers' memory adapting to the pinned set; a 25-minute run
reports it 2% low), and known order has its first trough after 1.11 N
requests and then cycles of 0.69 N requests whose means agree within 1%
(N = 524,288); only a window of whole cycles gives its level. Plan, in
this order: static pinning until ten minutes after 1.6 TB of reads,
known order to the end of its second whole cycle (2.56 N requests), a
direct reference of 8 minutes (it starts on servers that hold the
dataset). Predicted **[Simulated]** at 256 GiB: 1.27 MB (static
pinning) and 1.29 to 1.30 MB (known order) of disk reads per sample,
the two policies within 1% to 2.5% at an equal disk rate. **Budget:
5.2 to 5.5 TB expected; approved hard limit 6.5 TB (the earlier 4.2 TB
was too small).** **It was not started on 2026-12-02:** the user's job
that holds c28 ended at 00:09:43 (**the node's epilog then kills every
process of the user on c28**, the cache server and the session
included), other users were reading 1.65 GB/s from BeeGFS (0.01 GB/s
during the 64 GiB reference runs; answered from the storage servers'
memory, the monitored disks were idle), and 17 of the 39 listed client nodes
were idle. `run_series.sh` now refuses to start unless the holding job
on c28 outlasts the series and other users read less than 0.10 GB/s (a
threshold chosen here, not by the user); **a timed run under a large
foreign load needs the user's decision.** The user on 2026-12-03: plan
and total budget stay; wait until the three launch conditions hold
(Slurm time on c28, other users below 0.10 GB/s, 20 listed client nodes
idle), preferably with disk counters on six storage servers; keep the
0.10 GB/s threshold and report before relaxing it if the background
load persists; no further implementation. **State on 2026-12-03,
10:30: the load persists** (0.47 to 1.70 GB/s in 56 checks overnight,
never below 0.10; submitted in batches of 12-hour jobs; answered from
the storage servers' memory, data disks idle). **The user at 11:55:
keep waiting at 0.10 GB/s; report again on the morning of 2026-12-04
before any relaxing; nothing new while waiting.** `wait_conditions.sh`
logs the conditions to `conditions.csv`. The rehearsal alone ran on
2026-12-02 as a functional test and passed (48.4 GB, counted against
the 6.5 TB: start the series with `BASE_GB=52067.6 LIMIT_GB=6500`;
state in the plan's log, section 10). Check
[WORKLOG.md](WORKLOG.md) for the latest state before starting work.

Research direction, fixed by the user: **Online Reuse-Aware CXL Caching for
Distributed Training.** Since 2026-11-24 the mechanism under study is the
existing known-order replacement extended with two-epoch lookahead (jobs
announce their file order two epochs ahead) and asynchronous prefetching
from BeeGFS into CXL memory, with prefetching, admission, and eviction
managed together (`docs/research_idea.md`, sections 4 and 9; decision D009).
Replacement exists in the simulator and the prototype. Two-epoch lookahead
(policy `known:epoch2`) and a minimal prefetcher exist since
`2026-11-24-two-epoch-lookahead-prefetch` and were measured with four
training jobs only: prefetching removed the waiting of one-stream jobs on
cold files, as eight read streams in the job also do; the longer lookahead
changed no waiting; under a storage-bandwidth deficit prefetching is
expected to do nothing (simulated), and with 40 emulated jobs at the
storage limit it did nothing (2026-11-25, one run). Treat every statement
about them in steady state or with GPU training as a hypothesis. The three research questions are
unchanged in number and direction (`docs/research_questions.md`).

The CosmoFlow code, its TensorFlow environment, and the datasets come from
earlier work and live outside this repository and outside the project's BeeGFS
root. They are used in place and must not be modified. Earlier experiments are
in `~/CXL` (other branches); cite them as historical, with their source. See
`workload_configs/cosmoflow/README.md` and `hardware/c33.md`.

## Where things are

| Path | Content |
|---|---|
| `README.md` | Overview and navigation |
| `WORKLOG.md` | Chronological log; update after meaningful changes |
| `docs/project_overview.md` | Motivation, evidence labels, what is known |
| `docs/research_idea.md` | The research idea, first evidence, refined hypotheses |
| `docs/workload_selection.md` | Candidate workloads against the selection criteria |
| `docs/research_questions.md` | Tentative RQs, hypotheses, analytical notes |
| `docs/experiment_plan.md` | Phased roadmap and experiment conventions |
| `docs/related_work.md` | Literature tracking |
| `docs/decisions.md` | Architecture and research decision log |
| `docs/storage.md` | Home vs. BeeGFS layout, quotas, cache redirection |
| `docs/experiments/` | `INDEX.md`: one row per experiment (the tracked record). `TEMPLATE.md`: summary template |
| `docs/slides/` | Slides made on request. Local only, not tracked |
| `hardware/` | Machine facts: `c28.md` (CXL, development), `c33.md` (A100, historical), `c39.md` (client nodes c39 and c44 for data-path measurements; GPU nodes c24 and c38 and the nodes of the multi-job training runs; BeeGFS storage servers) |
| `workload_configs/` | Lightweight workload configs and launch instructions |
| `system/` | Minimal cache prototype: data plane (`cc_server.c`), control plane (`cc_manager.py`), server (`cc_server.py`), client (`cc_client.c`, `cc_client.py`; with direct bypass and client-side admission since 2026-12-01), checker against the simulator (`cc_verify.py`) |
| `simulator/` | Trace-driven cache policy simulator (`cachesim.py`, `crossjob.py`); its policy classes are also the cache server's |
| `benchmarks/` | Microbenchmarks: `remote_cache/` (Mercury data path to DRAM or CXL memory), `train_io/` (CosmoFlow input pipeline, compute-only, instrumented training, access traces) |
| `scripts/`, `configs/`, `tests/` | Automation, configurations, tests |
| `experimental_results/` | One dated directory per experiment: plan, summary, small results. Local only, not tracked |

## 1. Research integrity

1. Never fabricate experimental results. If a number was not measured, do not
   write it as a result.
2. Never describe simulated measurements as real hardware measurements. Label
   every result as real hardware, simulation, or analytical.
3. Clearly label hypotheses and assumptions. Use the evidence labels defined in
   `docs/project_overview.md`: Observed, Historical, Simulated, Analytical,
   Hypothesis, Assumption, Planned.
4. Preserve negative results. Do not delete or bury experiments that
   disappoint.
5. Compare new policies against strong baselines. Static pinned caching with
   admission bypass, DRAM caching under the same memory budget, and
   prefetching are the baselines to beat. LRU alone is not a strong baseline.
   Since prefetching is part of the mechanism (2026-11-24): measure
   replacement and prefetching separately and together, and keep
   prefetching without reuse-aware replacement and a loader with enough
   read streams of its own as baselines.
6. Do not overstate novelty or performance improvements.
7. Prioritize end-to-end training performance over intermediate metrics.
8. Do not assume a cache hit rate improvement guarantees faster training.
9. Results from c28 (CXL memory, RTX 4060 Ti) and c33 (A100, earlier CosmoFlow
   runs) come from different systems. Never combine them as if they were one
   integrated end-to-end CXL experiment.
10. The numbers in the project brief (c33 throughput, BeeGFS bandwidth, reuse
    distances) are historical context. Do not present them as new measurements
    or as proof that CXL caching accelerates training.

## 2. Development workflow

Before modifying code:

1. Inspect the relevant existing files.
2. Understand the current implementation.
3. Check existing documentation and experimental results.
4. Identify the smallest necessary change.
5. Avoid unrelated refactoring.

After meaningful changes:

1. Run appropriate tests when available.
2. Document what changed.
3. Record what was actually verified, and what was not.
4. Update `WORKLOG.md`.
5. Document unresolved issues.

Git: do not commit or push unless asked. Do not create nested repositories.

Never list Claude, or any AI tool, as author or co-author of anything that is
committed or pushed. Add no attribution line or trailer (`Co-Authored-By`,
"Generated with", session links) to commit messages or pull requests. Commits
are authored by the user only. Check `git log` for such trailers before every
push.

## 3. Experiment workflow

Every experiment must include:

- Experiment name (`YYYY-MM-DD-<short-name>`, the day it starts; never reused).
- Objective.
- Hypothesis, written before the run.
- Baselines.
- Hardware environment (reference `hardware/<host>.md`).
- Software environment.
- Configuration.
- Methodology.
- Raw result location.
- Results.
- Interpretation.
- Limitations.
- Git commit identifier when available.

Also:

- Record the timestamp, and random seeds where relevant.
- Never overwrite existing raw results without explicit approval. Use a new
  experiment ID or run directory.
- Do not start training runs, benchmarks, or long jobs without being asked.
- Before proposing an experiment (rule of the user, 2026-12-01), state in
  its plan: which existing research question it addresses; which
  unresolved hypothesis it tests; what it adds to earlier experiments; and
  whether a smaller experiment or a simulation can answer the same
  question. Do not propose an expensive experiment that only refines an
  existing number. Ask for approval before any further large hardware
  experiment.

Organization of experiments (set by the user on 2026-11-12):

- Experiments are organized by date. Each experiment has one directory,
  `experimental_results/YYYY-MM-DD-<short-name>/`, named after the day it
  starts. Everything about it goes there: `plan.md` (hypotheses, written
  before the run), `summary.md`, `metadata.json` (from
  `experimental_results/metadata_template.json`), small tables, figures, and
  scripts used only by that experiment.
- `summary.md` is required whenever the directory holds results or more than
  a few files. It says what was done on which day, the results, the
  interpretation, and the limitations. Template: `docs/experiments/TEMPLATE.md`.
- An experiment that continues on a later day stays in its directory. A new
  question gets a new dated directory.
- Large raw data goes to `$CXL_TRAINING_DATA_ROOT/results/<same name>/`.
- Experiment directories are **not tracked by Git and not pushed**. The only
  tracked record is one row per experiment in `docs/experiments/INDEX.md`:
  date, name, question, type, status, and a one- or two-sentence outcome,
  including negative outcomes. Keep that row current.
- Tracked documents refer to an experiment by its name and to the index. They
  do not link into `experimental_results/`.
- Slides go to `docs/slides/` with dated file names. That directory is not
  tracked either. Do not edit past decks; add a new one.

## 4. Hardware safety

Do not perform machine-level changes without explicit approval. This includes:

- BIOS changes.
- CXL decoder configuration.
- DAX device reconfiguration.
- NUMA memory online/offline operations.
- Kernel parameter changes.
- Device formatting.
- Mount/unmount operations.
- Modifications affecting other users.

Read-only inspection (`lscpu`, `numactl -H`, `cxl list`, `daxctl list`,
`nvidia-smi`, `df`, `quota`) is allowed.

c28 is a shared machine. `/dev/dax2.0` is in use by a famfs mount at
`/mnt/famfs/dax2.0`, and other users have data on `/mnt/local` and BeeGFS.
Do not touch what this project did not create.

`/dev/dax0.0` and `/dev/dax1.0` can be opened by this user (group `kmem`,
since 2026-11-11). The user stated on 2026-11-12 that nobody else uses these
two devices. The user's own other projects do use them at times (seen on
2026-11-12): check for processes that map them before every use. They have no
file system, so a write overwrites whatever earlier work left there. Since
2026-11-24 the user's standing instruction is: these two devices may be
mapped and written in full without asking again, as long as no process maps
a DAX device at that moment. Name the device and byte range in the
experiment plan all the same. `dax2.0` and its famfs mount stay off limits.

Do not clear caches system-wide (`drop_caches`) or run other disruptive
operations on shared machines. Get cold reads by choosing files that have not
been read, and evict per file if a local file system is involved.

`.claude/settings.json` makes Claude Code ask for confirmation before `sudo`
and common device-changing commands. It is a backstop, not a complete list.
The rule above applies to every command.

## 5. Storage rules

- Respect the 40 GB home quota. The repository must stay lightweight.
- Use BeeGFS for large datasets, workloads, traces, checkpoints, results, and
  temporary files: `CXL_TRAINING_DATA_ROOT=/mnt/beegfs/ghu4/cxl-train-cache`
  with `workloads/`, `datasets/`, `checkpoints/`, `traces/`, `results/`, `tmp/`.
- Never silently download or copy large files into home. This includes package
  caches, Python environments, and build trees. See `docs/storage.md` before
  installing anything.
- Code and scripts read `CXL_TRAINING_DATA_ROOT`. Do not hardcode
  machine-specific storage paths in source code.
- Do not modify `~/.bashrc`, `~/.profile`, or other shell startup files.
- BeeGFS is shared and has no per-user quota. Do not assume the space shown by
  `df` is available to this project. Do not overwrite, move, or delete files
  this project did not create.
- CXL memory is an experimental cache tier, never persistent dataset storage.

## 6. Research focus

- Keep the repository dedicated to CXL-based caching for training acceleration.
- Do not introduce unrelated LLM serving or KV cache research.
- Do not design additional system components merely to increase apparent
  research complexity.
- Every proposed mechanism should address an experimentally supported problem.
- Do not commit to an implementation architecture before measurements justify
  it. Do not assume future-aware replacement beats simple policies; see
  analytical note A1 in `docs/research_questions.md`.
- Do not add frameworks, dependencies, or abstraction layers before they are
  needed.

## 7. Documentation

Use English for source code, comments, research documents, experiment reports,
commit messages, and figure labels.

Keep documentation concise, technically precise, and reproducible.

- Record direction-changing choices in `docs/decisions.md`.
- Record changes to research questions in the revision log of
  `docs/research_questions.md`.
- In `hardware/`, keep provided context, verified observations (with date and
  command), and open items separate.
- In `docs/related_work.md`, do not record paper details that were not checked
  against the paper.
