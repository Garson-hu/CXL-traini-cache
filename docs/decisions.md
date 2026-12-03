# Architecture and Research Decision Log

Record decisions that shape the system, the experiments, or the research
direction. Add new entries at the end. Do not rewrite old entries: if a
decision is reversed, add a new entry and mark the old one as superseded.

## Entry template

```markdown
## D<NNN>: <Title>

- **Decision ID:** D<NNN>
- **Date:** YYYY-MM-DD
- **Status:** Proposed | Accepted | Superseded by D<NNN>
- **Problem:** What needs to be decided and why now.
- **Alternatives:** Options considered, including doing nothing.
- **Chosen approach:** What was decided.
- **Rationale:** Why this option.
- **Supporting evidence:** Measurements, experiment IDs, documents. State
  "none" when the decision is not based on measurements.
- **Consequences:** What this enables, costs, or rules out.
```

---

## D001: Repository organization

- **Decision ID:** D001
- **Date:** 2026-11-11
- **Status:** Accepted
- **Problem:** The project needs one place for research documents, system
  code, simulation, benchmarks, experiment records, and hardware notes that
  stays navigable as the project grows.
- **Alternatives:**
  1. Single flat repository with ad hoc directories.
  2. Separate repositories for the system, the simulator, and the paper.
  3. One repository with a fixed top-level directory per concern.
- **Chosen approach:** Option 3. Top-level directories: `docs/`, `hardware/`,
  `workload_configs/`, `system/`, `benchmarks/`, `simulator/`, `scripts/`,
  `configs/`, `tests/`, `experimental_results/`. Directories for code that
  does not exist yet contain only a README. One addition to the initial
  specification: `docs/storage.md`, the single reference for storage layout
  and cache redirection, and `configs/env.example.sh`, the example environment.
- **Rationale:** One repository keeps code, the experiments that used it, and
  the claims based on them under the same commit history, which is what
  reproducibility needs. Placeholder READMEs fix where things go without
  committing to an internal design.
- **Supporting evidence:** None. Organizational decision.
- **Consequences:** No internal architecture for `system/` or `simulator/` is
  implied. Splitting a component into its own repository later remains
  possible. No build system, framework, or dependency is introduced yet.

## D002: Storage separation between home and BeeGFS

- **Decision ID:** D002
- **Date:** 2026-11-11
- **Status:** Accepted
- **Problem:** The home directory has a strict 40 GB quota, of which about
  26 GiB was already in use on 2026-11-11. Workloads, datasets (about 178 GB
  for CosmoFlow), traces, checkpoints, and raw results do not fit.
- **Alternatives:**
  1. Keep everything in the repository and rely on `.gitignore`.
  2. Keep large data on node-local NVMe (`/mnt/local`).
  3. Keep the repository in home and all large data under a dedicated BeeGFS
     root, addressed through one environment variable.
- **Amended 2026-11-12:** the root was created as
  `/mnt/beegfs/ghu4/cxl-training-cache` and renamed to
  `/mnt/beegfs/ghu4/cxl-train-cache` at the user's request, to match the
  repository name. The decision itself is unchanged.
- **Chosen approach:** Option 3. Large data lives under
  `/mnt/beegfs/ghu4/cxl-train-cache` with subdirectories `workloads/`,
  `datasets/`, `checkpoints/`, `traces/`, `results/`, `tmp/`. Code refers to
  it only through `CXL_TRAINING_DATA_ROOT`. The repository holds small
  summaries and references to raw results. Details: [storage.md](storage.md).
- **Rationale:** Option 1 still consumes home quota. Option 2 is machine-local
  and shared, and BeeGFS is also the storage system whose I/O the project
  studies. One environment variable keeps machine-specific paths out of code.
- **Supporting evidence:** Read-only checks on 2026-11-11: `quota -s` for home;
  mount, write access, and capacity for BeeGFS. Recorded in
  [storage.md](storage.md).
- **Consequences:** Raw results are not versioned by Git, so each experiment
  must record its raw result path and Git commit in its metadata. BeeGFS shows
  no per-user quota, so the project has to watch its own usage of the shared
  file system. CXL memory is not a storage location: it is a cache tier only.

## D003: Research direction and where to look for the contribution

- **Decision ID:** D003
- **Date:** 2026-11-12
- **Status:** Accepted (direction set by the user); the narrowing in "Chosen
  approach" is proposed on the basis of first evidence
- **Problem:** The project needs a contribution that can carry a systems paper
  (FAST or ATC). The user set the direction: an online reuse-aware cache in
  CXL memory, served remotely over Mercury, for distributed training. The
  first trace replay had to show whether that mechanism has a problem to solve.
- **Alternatives:**
  1. Reuse-aware replacement for a single training job.
  2. Reuse-aware replacement for a cache shared by concurrent jobs on one
     dataset, without changing any job's sample order.
  3. No policy contribution: a systems study of a remote CXL cache with static
     retention.
- **Chosen approach:** Pursue alternative 2 and drop alternative 1.
  Alternative 3 remains the fallback. No system design is fixed.
- **Rationale:** For one job, static retention is optimal, by argument (note
  A1), in simulation on a real trace, and in published practice. With two jobs
  on one dataset, a future-aware reference avoids far more storage reads than
  static retention or LRU on a real trace, so there is room for a policy.
- **Supporting evidence:** `2026-11-12-cache-policy-replay` ([experiments/INDEX.md](experiments/INDEX.md))
  (simulation on three real traces and four synthetic compositions);
  [related_work.md](related_work.md) for what exists. No hardware measurement
  supports this decision.
- **Consequences:** The contribution has to be argued against Quiver (shared
  cache across jobs, by changing the order) and NoPFS (known future order,
  within one job). The simple online candidate is not yet strong enough. The
  next experiments are a real multi-job trace with job identity and a policy
  that uses each job's known order. Nothing about CXL or training time follows
  from this decision.

## D004: Do not build the remote CXL cache yet; settle the order-preservation question first

- **Decision ID:** D004
- **Date:** 2026-11-12
- **Status:** Superseded by D005 (it was a proposal and was not adopted as
  stated)
- **Problem:** D003 chose order-preserving replacement for a cache shared by
  concurrent jobs. The second trace replay shows that this works, and also
  that coordination which reorders the jobs' reads (as in Quiver) serves far
  more from a small cache when jobs of equal speed share one dataset. The
  project has to decide what to do before any system is built.
- **Alternatives:**
  1. Start implementing the remote CXL cache with the known-order policy.
  2. First examine the three things the case rests on: whether keeping each
     job's sampling order is a requirement, whether real job mixes have
     unequal speeds or partial overlap, and whether storage limits training
     with concurrent jobs on this system.
  3. Switch to order-changing coordination as the basis and treat the
     known-order policy as a component for the cases it does not cover.
  4. Fall back to alternative 3 of D003: a systems study of a remote CXL cache
     without a policy contribution.
- **Chosen approach:** Proposed: alternative 2. Alternatives 3 and 4 stay
  open and depend on what alternative 2 finds.
- **Rationale:** The policy result is positive only among order-preserving
  caches. On the one real multi-job trace the Quiver-inspired replay is ahead
  by 18 to 28 points at 5% to 20% capacity. The settings in which the known-order policy is
  ahead (unequal speeds, partial overlap) exist only as synthetic
  compositions. None of the three open points needs the cache to be built.
- **Supporting evidence:** `2026-11-12-cross-job-known-order`
  ([experiments/INDEX.md](experiments/INDEX.md)), simulation only;
  [related_work.md](related_work.md) section 4;
  [research_idea.md](research_idea.md) sections 4 and 6 (numbered 5 and 7
  since 2026-11-24). No hardware
  measurement supports this proposal.
- **Consequences:** No cache implementation and no Mercury work for now. The
  next steps are an analysis of what order-changing coordination would require
  from CosmoFlow's input pipeline, collection of real multi-job traces with
  job identity logged, and `2026-11-11-training-io-characterization` with
  concurrent jobs. If keeping the order turns out not to be required, D003's
  choice has to be revised.

## D005: Research direction fixed; data path rules for the cache from measurements

- **Decision ID:** D005
- **Date:** 2026-11-15 (the direction was set by the user on 2026-11-12)
- **Status:** Part 1 accepted (decision of the user). Part 2 proposed, from
  measurements.
- **Problem:** D004 proposed to settle the order-preservation question before
  any system work. The user instead fixed the research idea and RQ1 to RQ3
  and asked for a characterization of the remote CXL data path. That
  characterization now constrains how a cache on this hardware has to move
  data.
- **Alternatives:** for the data path: (a) the NIC reads and writes the CXL
  store directly in both directions; (b) every transfer goes through a DRAM
  buffer, as in FitCache; (c) reads directly from the CXL store, writes into
  it only by the CPU.
- **Chosen approach:**
  1. Accepted: the central direction (online reuse-aware CXL caching for
     distributed training, RQ1 to RQ3) is fixed. Single results do not change
     it; limitations are analysed within it.
  2. Proposed: alternative (c). Hits are served by the NIC from the CXL store
     without a copy. Admissions enter CXL through the CPU: the server reads
     the file into the store, or data lands in a DRAM buffer and is copied.
     The NIC never writes into CXL memory.
- **Rationale:** measured on c28 with clients c39 and c44. NIC reads of CXL
  memory run at the link limit and equal DRAM. NIC writes into CXL memory are
  capped at 4.24 GB/s on both devices and cut concurrent reads by 94%. CPU
  writes into CXL cost the same as into DRAM and do not disturb reads.
- **Supporting evidence:** `2026-11-12-remote-cxl-data-path`
  ([experiments/INDEX.md](experiments/INDEX.md)), real hardware; no training
  run.
- **Consequences:** the same experiment shows two limits that any design in
  this direction has to address: the cache reduces I/O time only for data the
  storage servers do not hold in memory (with a dataset in their memory, no
  cache was faster in the replay), and one server port (12.3 GB/s) is the
  ceiling for all clients together. The evaluation therefore needs datasets
  or job mixes beyond the storage servers' memory, and a miss path that is
  not slower than a direct read. The cause of the NIC write limit is open.

## D006: Evaluation workload, and how the evaluation reaches a storage-bound regime

- **Decision ID:** D006
- **Date:** 2026-11-16
- **Status:** Proposed, for the user to confirm
- **Problem:** The cache can shorten training only where training waits for
  storage. Measured on this cluster: one CosmoFlow job on an RTX 4060 Ti needs
  17 samples/s, and with a parallel reader it gets 112 or more from cold
  BeeGFS and does not wait. Data in host memory, the upper bound for a cache
  of file bytes, gains nothing there. An end-to-end evaluation needs a
  workload and a demand level at which the cache can change something.
- **Alternatives:**
  1. Real training only, with as many concurrent jobs as GPU nodes can be
     obtained. The shared first-read supply of BeeGFS (0.74 GB/s at 32
     streams, about 255 samples/s) is passed at about 15 jobs on these GPUs.
  2. Real training with the benchmark's sequential reader, which does wait
     for storage (60% of the time on cold data).
  3. The real input pipeline with a consumer that takes batches at a measured
     GPU rate, for the demand that the available GPUs cannot generate; real
     training on the GPUs that exist. Reported as two separate tiers.
  4. A workload with higher demand per accelerator: MLPerf Storage 3D U-Net
     through DLIO, with emulated accelerators and synthetic data.
- **Chosen approach:** Proposed:
  - Workload: full CosmoFlow (1.52 TB), several concurrent jobs with
    independent seeds on the shared dataset. Alternative workload if a second
    one is wanted: alternative 4.
  - Baseline: every job uses the parallel reader. A cache has to beat
    parallel reading with prefetch, not the sequential reader.
  - Demand: alternative 3. Real training is reported as training; runs with
    emulated consumption are reported as I/O results and never as training
    speedup.
  - Alternative 2 may illustrate the cost of cold storage. It is not a
    comparison in which a cache is credited.
- **Rationale:** Alternative 1 alone needs about 15 GPU nodes for many hours
  and still sits at the edge of the limit. Alternative 2 credits a cache with
  what a configuration change gives for free. Alternative 4 leaves the
  workload for which the project has data, code, and traces. Alternative 3
  keeps real data, real decoding cost, and real access orders, and states
  openly which part is emulated; it is the method of MLPerf Storage.
- **Supporting evidence:** `2026-11-16-workload-io-validation`
  ([experiments/INDEX.md](experiments/INDEX.md)): real training and
  input-pipeline measurements on c28, c24, c38; storage probes; the demand
  thresholds are analytical. [workload_selection.md](workload_selection.md).
- **Consequences:**
  - A claim that the cache accelerates training needs real training to show
    it. The measurements predict that it will not on this cluster below about
    15 concurrent jobs. This is a limit of the available GPUs and has to be
    stated in any result.
  - On a 16-core node the input pipeline's CPU cost (about 73 ms per sample)
    caps supply at 209 samples/s. A cache of compressed files cannot lift
    that. The cache unit (compressed file or decoded sample) stays an open
    design point.
  - Runs at the storage limit read hundreds of GB of cold data per ten
    minutes from shared storage. They need the user's approval and a quiet
    time.
  - An instrumented run on c33's A100 becomes possible after 2026-11-21 (the
    node is allocated to another user until then).
- **Addendum, 2026-11-16 (evidence from `2026-11-16-loader-gpu-scaling`,
  the proposal itself is unchanged):** eight real concurrent jobs with the
  baseline reader do not wait for cold storage and draw 0.39 GB/s, half of
  the shared first-read supply; this supports the estimate that real training
  on these GPUs meets the storage limit only near 15 jobs. A job does wait
  with exactly one read stream (26% to 41.5% of the time; memory-resident
  data 1.35 to 1.70 times faster). Candidate configurations for the cache
  experiment are therefore: one read stream per job, alone and as eight
  concurrent jobs, with the baseline reader as the comparison in every case.
  A gain shown only against a single-stream loader is a gain that a second
  stream also gives; any result has to say so. The "8 readers" named in this
  entry are tf.data's interleave with cycle length 8, which reads up to 24
  files at once.
- **Addendum, 2026-11-17 (evidence from `2026-11-17-multi-gpu-io-saturation`,
  the proposal itself is unchanged and still waits for the user):**
  alternative 1 was tried with real training on up to 20 GPU nodes. The
  storage limit exists where it was estimated: jobs with eight read streams
  do not wait at 15 jobs and wait 20% of the time at 20 jobs, where the
  storage delivers 0.76 GB/s of first reads against a demand of 0.95 GB/s.
  Memory-resident input restores the full rate (1.24 times in aggregate;
  1.38 times against jobs with two read streams). So a real-training tier of
  the evaluation is possible on this cluster without emulated consumption:
  20 concurrent jobs, compared against the same jobs with enough read
  streams. Its cost and limits: it needs every idle RTX 4060 Ti node of the
  cluster at once (Slurm did not always start jobs on four of them), the
  headroom is at most 1.24 to 1.38 times, and the runs so far are single
  short runs in which every first read is cold by construction. Alternative
  3 (emulated consumption for higher demand) stays the way to go beyond
  that headroom.

## D007: Architecture of the minimal cache

- **Decision ID:** D007
- **Date:** 2026-11-17
- **Status:** Accepted for the prototype. Made while implementing the task
  "E008"; the user asked for a minimal working cache that builds on the
  existing Mercury code and the existing policies, and has not reviewed this
  entry.
- **Problem:** The policies exist as Python classes of the trace simulator.
  The data path that was measured to work (hits read by the NIC from CXL
  memory, admission by a CPU copy from DRAM) exists as a C benchmark over
  Mercury. A cache needs both, plus metadata that stays consistent while
  several jobs hit, miss, admit, and evict at once.
- **Alternatives:**
  1. Reimplement the policies in C inside the server.
  2. A separate metadata service that clients consult before they talk to
     an unchanged data server.
  3. One server process: the data plane in C as a library, the control plane
     in Python in the same process, calling the simulator's policy classes.
- **Chosen approach:** Alternative 3 ([system/](../system/README.md)).
  - Data plane derived from the data-path benchmark: one registered store of
    fixed slots, DRAM or a devdax byte range; hits are zero-copy; misses go
    BeeGFS, DRAM buffer, client, and then, if admitted, a CPU copy into the
    slot. The NIC never writes into the store.
  - Control plane: one thread owns every table and takes every decision.
    The data plane hands it events and executes its answers. A slot is
    reused only when no transfer reads it.
  - Policies are the simulator's classes, unchanged. Objects are one unit
    each and the capacity is a number of fixed slots.
  - A job announces its seed, epoch length, total accesses, and the order of
    each epoch; requests carry epoch and position and are processed in
    position order per job.
- **Rationale:** Alternative 1 creates a second implementation of the
  policies that has to be kept equal to the first. Alternative 2 adds a round
  trip per request and lets clients write into the store. Alternative 3 keeps
  one implementation of the policies, lets the simulator check the server on
  the server's own log, and removes races by giving the metadata one owner.
  Its cost, the interpreter on the request path, was measured.
- **Supporting evidence:** `2026-11-17-cxl-cache-integration`
  ([experiments/INDEX.md](experiments/INDEX.md)): the manager's decisions
  equal the simulator's on every recorded trace tried and on the logs of the
  running server; the control plane costs 7 to 9 microseconds of CPU per
  request and the server delivers 12.3 GB/s of hits from DRAM and from CXL
  memory alike, the limit of the link; every object returned in the tests
  equals its file.
- **Consequences:**
  - The request rate of the server is bounded by one interpreter thread.
    At 2.9 MB per object the link is the limit long before that; for small
    objects it would not be.
  - Fixed slots waste 15% of the store for CosmoFlow and tie the slot size
    to the largest object. Variable-size allocation is open.
  - The simulator and the server now share code: a change to a policy class
    changes the server.
  - No persistence, one server, trusted clients. These are limits of the
    prototype, not decisions about the final system.


## D008: How a cache configuration is judged on this cluster, and how demand beyond the GPUs is produced

- **Decision ID:** D008
- **Date:** 2026-11-18
- **Status:** Proposed. Follows from experiment
  `2026-11-18-large-working-set-reuse`; the user has not reviewed this
  entry. It does not change the research direction or RQ1 to RQ3.
- **Problem:** Two results of that experiment change what an evaluation of
  the cache has to measure. First, the storage servers' memory (about 650
  GiB, working like a recency cache of roughly 600 GiB under load) serves
  40% of the bytes of 20 jobs on the full shared dataset, and those jobs do
  not wait for direct BeeGFS; the storage limit is reached at about 26 jobs
  of the available GPU class, the number of suitable nodes that exist.
  Second, in simulation with that memory behind the cache, known order's
  lead in bytes served by the cache (49% against 15% for static pinning at
  256 GiB) does not reduce what the disks have to deliver, because the
  cache then serves the re-reads the servers would have served.
- **Alternatives:**
  1. Keep judging policies by the cache's byte hit rate and by training
     runs with 20 jobs.
  2. Judge a configuration by what reaches the disks (measured on the
     storage servers) and by the jobs' waiting, with the servers' memory in
     the path; produce demand above the storage limit by emulating the read
     side of more jobs (the harness's paced loader, the real input pipeline
     without a GPU), and confirm with real training at the largest job
     count the cluster allows.
  3. Look for another cluster or storage system first.
- **Decision (proposed):** Alternative 2.
- **Rationale:** With 20 jobs there is no storage stall to remove, so
  alternative 1 cannot show an end-to-end effect in either direction, and
  the hit rate alone is misleading when a server-side cache sits behind the
  CXL cache. Alternative 2 measures the quantity that limits training and
  can reach the regime the research question is about with the hardware at
  hand. Alternative 3 is not excluded by it.
- **Supporting evidence:** `2026-11-18-large-working-set-reuse`
  ([experiments/INDEX.md](experiments/INDEX.md)): supply to 160 streams
  equals the cold ceiling divided by the cold share (measured at 1, 0.5,
  0.33); 20 emulated jobs on the full dataset wait 0.8%, 26 wait 3%; the
  two-level result is simulated only.
- **Consequences:**
  - Results obtained with emulated jobs are measurements of the data path
    and the storage, not of training, and have to be labelled so.
  - A comparison of static pinning and known order through the real cache
    at 32 to 40 emulated jobs is the next experiment; it needs 9 to 10 TB
    of BeeGFS reads and the user's go-ahead.
  - If that comparison confirms the simulation, the value of a reuse-aware
    policy on this kind of storage has to be argued for systems whose
    servers keep less than the cache does; that would be a finding to
    report, not a reason to change direction on one experiment.

## D009: Mechanism extended with two-epoch lookahead and asynchronous prefetching

- **Decision ID:** D009
- **Date:** 2026-11-24
- **Status:** Accepted (decision of the user, given as a refinement of the
  research idea and the research questions). The details listed under
  "Consequences" are open.
- **Problem:** The mechanism studied so far is replacement: a shared cache
  keeps the files that the jobs' announced orders say are needed soonest.
  It serves two to three times the bytes of static pinning from the cache
  in simulation and in the prototype. No end-to-end gain has been measured:
  with 20 jobs on reused data the storage, with its servers' memory, keeps
  up (`2026-11-17-cxl-cache-integration`,
  `2026-11-18-large-working-set-reuse`). Replacement acts only on data that
  is read again; it does nothing for the time a first read takes.
- **Alternatives:**
  1. Keep the mechanism as it is and look only for a regime in which
     replacement alone shows a gain.
  2. Extend it: jobs announce their order two epochs ahead, and the cache
     prefetches upcoming files that it does not hold, managed together with
     admission and eviction.
  3. Change the direction.
- **Decision:** Alternative 2. The direction (Online Reuse-Aware CXL
  Caching for Distributed Training) and the three research questions stay;
  their wording is refined ([research_questions.md](research_questions.md),
  revision log of 2026-11-24). The existing known-order replacement is kept
  and not redesigned without need. Cross-job reuse and the distributed CXL
  architecture stay the focus. The non-evictable famfs mode of the earlier
  code is supported separately where relevant.
- **Rationale (as given with the refinement, and from the measurements):**
  the announced order that replacement uses also says which uncached files
  will be asked for and roughly when, so the cache can fetch them before
  the request. A prefetch hides a read only if it finishes before the
  request; two-epoch lookahead gives more time for that, most of all near
  epoch boundaries, without guaranteeing it. Prefetching cannot remove a
  sustained deficit of storage bandwidth, and cache hits alone do not show
  that training is faster.
- **Supporting evidence:** none for prefetching in this project: it is not
  implemented and not simulated. Context from measurements
  ([experiments/INDEX.md](experiments/INDEX.md)): jobs with one or two read
  streams wait for storage while the storage is below its limit
  (`2026-11-16-loader-gpu-scaling`, `2026-11-17-multi-gpu-io-saturation`);
  a second read stream in the job removed that wait for up to eight jobs;
  the storage supplies a cold limit of 0.66 to 0.86 GB/s
  (`2026-11-18-large-working-set-reuse`). Longer lookahead for replacement:
  simulated only, small effect on hit rate
  (`2026-11-12-cross-job-known-order`).
- **Consequences:**
  - Hypotheses R9 to R13 in [research_idea.md](research_idea.md); phases 7
    to 9 in [experiment_plan.md](experiment_plan.md).
  - Prefetching was listed as a baseline in the project's rules. It stays
    one in the form "prefetching without reuse-aware replacement", next to
    static pinning and a loader with enough read streams; the evaluation
    measures replacement and prefetching separately and together.
  - Open, to be decided with measurements: the exact meaning of "two epochs
    ahead" (read for now as the rest of the current epoch plus the next
    one) and when a job announces it; how far ahead and how many prefetches
    at once; how prefetching and misses share the storage; how long a
    prefetched file is protected.
  - D008 (how a configuration is judged, proposed) applies unchanged and
    still awaits review; D006 is still proposed.
  - Nothing was implemented or run with this decision.
- **Addendum, 2026-11-24, after `2026-11-24-two-epoch-lookahead-prefetch`:**
  the extension exists in a minimal form (two-epoch lookahead read as the
  rest of the current epoch plus the next one; prefetch candidates go
  through the unchanged ranked admission). First evidence: prefetching
  removes the waiting of one-stream training jobs on cold files (39.5% to
  0.5%), a direct job with eight read streams waits as little, prefetching
  reads 8% to 11% more from BeeGFS than replacement alone, and two-epoch
  lookahead changed no waiting. Simulated only: no effect under a
  bandwidth deficit. The decision stands; what prefetching is for (jobs
  that cannot raise their own read parallelism) has to be stated when it
  is evaluated further.

## D010: Bypassed requests are read by the job's node (direct bypass); the centralized path stays

- **Decision ID:** D010
- **Date:** 2026-12-01
- **Status:** Accepted for bypassed requests (instruction of the user,
  task of `2026-12-01-direct-bypass-data-path`). For admitted misses see
  D011 (same day).
- **Problem:** In the minimal cache (D007) every miss is read by the
  server machine, one BeeGFS client with at most 12 connections to a
  storage server. In `2026-11-25-steady-state-cache-evaluation` known
  order was 22% above static pinning in steady state, and most of that
  was a higher disk rate in the known-order runs, not fewer disk reads
  per sample. Static pinning sends 85% of its requests through that path,
  known order 51%, so the path is part of the comparison.
- **Alternatives:**
  1. Keep the centralized path and only measure it.
  2. Direct bypass: a request that the cache neither serves nor stores is
     read by the job's node; hits and stored misses stay at the server.
  3. Also read stored misses on the job's node and push them to the
     server.
  4. More connections from the server machine (a mount setting of a
     shared machine; not ours to change).
- **Decision:** Alternative 2, as an option of the client; the
  centralized path stays the default and stays available for comparison.
  No decision of the manager or of a policy changes. Alternative 3 is to
  be evaluated before it is implemented.
- **Rationale:** it removes the server machine from the reads of a
  policy that stores nothing more, which is where the paths of the two
  policies differed most, at the cost of one small message per request.
- **Supporting evidence** (`2026-12-01-direct-bypass-data-path`,
  [experiments/INDEX.md](experiments/INDEX.md)): decisions equal with and
  without it (unit tests) and equal the simulator's on every run's log;
  every byte verified on every path; the input pipeline's batches
  unchanged. Cold files, 320 requests in flight: client-side bypass 0.78
  GB/s against 0.76 and 0.78 direct and 0.74 centralized; 40 emulated
  jobs with static pinning and direct bypass get what direct BeeGFS gets.
- **Consequences / open:** With direct bypass alone known order's stored
  misses (69% of its misses) still go through the server machine and
  static pinning's go nowhere near it; in a mix of that kind the requests
  through the server waited 7.5 times as long as the others, though the
  throughput was not lower. Alternative 3 is recommended before the
  steady-state comparison on the new path; its cost is expected to be
  small (objects pushed through a DRAM buffer into CXL memory ran at 12
  GB/s on 2026-11-15); the user decides. The comparison itself needs the
  user's approval of its budget.

## D011: Admitted misses are read by the job's node too (client-side admission)

- **Decision ID:** D011
- **Date:** 2026-12-01
- **Status:** Accepted (instruction of the user: "implement client-side
  admission so that both bypass and admission misses read BeeGFS directly
  from training nodes"). Implemented and validated the same day.
- **Problem:** With direct bypass alone (D010) known order still sends
  the 69% of its misses that it stores through the server machine, and
  static pinning sends none once it is full; in a mix of that kind the
  stored misses waited 7.5 times as long as the others. The two policies
  did not share one read path.
- **Alternatives:**
  1. Leave stored misses at the server (D010 as it was).
  2. The client reads a stored miss and sends the bytes to the server,
     which copies them into CXL memory (alternative 3 of D010).
  3. The client writes into CXL memory directly (the NIC writing into
     the store): measured on 2026-11-15 to be slow (4.2 GB/s) and to
     starve reads; not considered.
- **Decision:** Alternative 2, as a second option of the client,
  independent of direct bypass; the centralized path stays the default.
  No decision of the manager or of a policy changes. The manager accepts
  a client's bytes only while it waits for that object in that slot, and
  gives an admission up if its client does not send within a timeout.
  **Evaluations that compare cache policies with each other or with
  direct BeeGFS use both options**, so that every miss is read by the
  job's node.
- **Rationale:** it makes the read path of every cache policy the path
  of direct BeeGFS by construction, at the cost of one transfer of each
  stored file from the client to the server.
- **Supporting evidence** (`2026-12-01-direct-bypass-data-path`, second
  part, [experiments/INDEX.md](experiments/INDEX.md)): decisions equal
  with and without it (unit tests, all policies) and equal the
  simulator's on every run's log; every byte verified, hits on objects
  sent by clients included; the input pipeline's batches unchanged; 40
  emulated jobs on shared files, 6,524 admissions by the jobs, every one
  completed. Cost at the workload's rate: 0.34 ms per stored file
  (median). In a cold mix with 320 requests in flight a stored miss waits
  as long as a direct read, the throughput is that of direct reads
  (within 3%), and the storage servers are loaded as by direct reads.
- **Consequences / open:** every stored byte crosses the server
  machine's link once, so unpaced admission is limited to that link (12.2
  GB/s; the workload needs 0.6 to 0.7). Prefetched files are still read
  by the server. A client killed between the answer and its PUT is
  covered by unit tests only. No steady state has been run on this path.

## D012: No separate rerun of the steady-state comparison; the roadmap is refocused, and experiments are justified before they are proposed

- **Decision ID:** D012
- **Date:** 2026-12-01
- **Status:** Accepted (instruction of the user, task sheet "Complete
  E013 and Refocus the Research Roadmap"). Direction, research idea, and
  the three research questions are unchanged.
- **Problem:** After thirteen experiments most of the hardware budget of
  the last three went into one number (known order against static
  pinning at 256 GiB with 40 emulated jobs) and into the read path of the
  prototype. The questions the project is about (what CXL capacity buys,
  cross-epoch reuse, how the cache should be managed next to the storage
  servers' memory, end-to-end training) have little evidence.
- **Decision:**
  1. The steady-state comparison on the new read path that was proposed
     on 2026-12-01 (13.7 TB) is **not run as a separate experiment**. The
     path of D011 is used from the start in later large runs; the 256 GiB
     point is measured once, inside the capacity experiment.
  2. Priorities, in the order of the roadmap in
     [experiment_plan.md](experiment_plan.md): CXL capacity scaling;
     reuse-aware cache management next to the storage servers' memory
     (overlap, and the potential of complementary caching, by
     simulation); cross-epoch reuse; end-to-end evaluation (GPU training,
     DRAM baselines, capacity expansion, other workloads).
  3. **Known order stays the policy baseline. No new policy is designed
     or implemented before simulation has shown what it could gain.**
  4. The project does not optimize BeeGFS or its client; the read path
     was changed to make comparisons fair, and that work is finished.
  5. **Before an experiment is proposed, four things are written down**:
     which research question it addresses; which unresolved hypothesis it
     tests; what it adds to what earlier experiments already show; and
     whether a smaller experiment or a simulation can answer the same
     question. Expensive experiments that only refine an existing number
     are not proposed.
- **Rationale:** the user's instruction; and the validation of D011,
  which shows that the read path can be made equal by construction, so
  that the open quantity of the steady-state experiment (how much of the
  22% belongs to the policy) no longer blocks other work.
- **Consequences / open:** why the static runs of 2026-11-26/27 drew 14%
  to 16% less from the disks than the known-order runs stays unexplained
  (the centralized path accounts for 4% to 5% in short tests). It is
  recorded as a limit of that experiment, not pursued by itself.

## D013: What follows from the capacity and overlap analysis (decided in part on 2026-12-02)

- **Decision ID:** D013
- **Date:** 2026-12-01; decided in part on 2026-12-02
- **Status:** **Decided in part.** On 2026-12-02 the user asked (task
  sheet "E015") for the design of a complementary rule and its
  evaluation in simulation, with known order kept as the baseline and
  the cache server's policy unchanged, and for the DRAM against CXL
  check: the first half of alternative 3 below. Done in
  `2026-12-02-complementary-cache-management`; what follows from it is
  D014. The hardware set of alternative 2 is **not approved** and has
  not been run. The text below is as written on 2026-12-01.
- **Problem:** D012 made a new policy depend on what simulation shows it
  could gain, and hardware runs on what simulation cannot decide.
  `2026-12-01-capacity-scaling-reuse-analysis` has produced both.
- **What the analysis says** ([experiments/INDEX.md](experiments/INDEX.md)):
  1. The threshold for a complementary policy is passed: an offline
     reference leaves the disks 13% (256 GiB) and 20% (512 GiB) less than
     the better existing policy; at 128 GiB the gain (8%) is inside the
     model's error and at 64 GiB there is none.
  2. Known order is at the offline optimum of hits already; a better
     estimate of the next use gains nothing. The gain would come from
     another objective (keep what the storage servers' memory will not
     hold), not from more lookahead: for many jobs one-epoch lookahead
     shows 99% of the next uses that matter.
  3. The model cannot rank static pinning against known order (within
     about 8% of each other at every capacity).
- **Alternatives for the user:**
  1. Ask for a design of a complementary management rule (what it would
     use online: announced order, and an estimate of how long the storage
     servers keep a file), to be reviewed before anything is built; first
     in the simulator, against known order and static pinning, with the
     offline reference as its bound.
  2. First the minimal hardware set (static pinning and known order at 64
     GiB, one direct run; about 5.3 TB), which tests the capacity
     prediction and the model away from 256 GiB; the design afterwards.
  3. Both: the design and its simulation now (no hardware needed), and
     the minimal hardware set when it is approved.
  4. Neither: keep known order and static pinning, and move to
     end-to-end evaluation.
- **Recommendation (mine, not a decision):** alternative 3. The design in
  simulation costs nothing in storage traffic and has a bound to be
  measured against; the 64 GiB runs test the one prediction the model is
  least sure of.
- **Consequences / open:** any design has to face that the storage
  servers' memory is not under this project's control and that the model
  of it is biased behind caches that take the short reuses.

## D014: Whether complementary known order goes into the prototype (deferred by the user)

- **Decision ID:** D014
- **Date:** 2026-12-02
- **Status:** **Deferred** (decision of the user, task sheet "E017",
  2026-12-02, evening: "Record D014 as deferred: do not implement
  complementary caching at this stage."). The rule exists only as
  classes in two experiments' directories; the simulator's tracked
  policies and `system/` are unchanged. It was open until then; the
  text below is kept as it was written while it was open.
- **Problem:** `2026-12-02-complementary-cache-management` designed the
  simplest rule that follows from D013 (known order that does not spend
  a slot on a file which the storage servers are expected to hold at its
  next use; the expectation comes from the cache's own count of BeeGFS
  reads and a reach learned from whether its reads come from memory or
  from disk) and evaluated it in simulation only.
- **What the simulation says** ([experiments/INDEX.md](experiments/INDEX.md);
  all of it **[Simulated]**, with the model of the storage servers'
  memory of 2026-12-01):
  1. In the project's regime (8 to 40 jobs, servers' memory 0.2 to 0.4
     of the dataset) the rule leaves the disks less than the better of
     static pinning and known order at every capacity and in every
     epoch: 4%, 7%, 12.5%, 15% at 64, 128, 256, 512 GiB on the 40-job
     sequence, 74% to 95% of the offline reference's saving, with a third
     to a half of known order's admissions. The learned reach needs no knowledge
     of the servers and survives wrong starts, 30% wrong observations,
     and every change of the model that was tried (6.6% to 20.7% at 256
     GiB).
  2. **It is not consistent outside that regime**, which the plan had
     made a condition: with 2 jobs it gains nothing and is up to 3.4%
     worse than the better existing policy in two configurations; with a
     servers' memory of 0.84 of the dataset static pinning is better.
  3. The size of the saving is not established: at 64 and 128 GiB it is
     inside the model's validation tolerance, and no run of the rule on
     real storage exists. It trades cache hits for reads that the
     storage servers answer from memory, so BeeGFS serves more requests
     than behind known order; what that does to throughput is not
     modelled.
- **Alternatives for the user:**
  1. Leave the rule where it is. Run the capacity test of D013
     (static pinning and known order at 64 GiB, one direct run; about
     5.3 TB) with one addition that costs no storage traffic: the
     clients log the time of every read they send to BeeGFS. The run
     then also tests the rule's premise on real storage (can a reader
     tell a read from memory from a read from disk under load, and do
     the servers keep a file for the reach the rule learns), by
     replaying the rule's prediction over the logged reads. Decide on
     the prototype afterwards.
  2. Refine the rule in simulation first (a reach learned for the disk
     reads it causes instead of for balanced errors; a condition for few
     jobs and for a large servers' memory), with its own criteria
     written before the runs.
  3. Put the rule into the simulator's tracked code and the cache server
     now and compare static pinning, known order, and the rule at 256
     GiB in steady state (about 14 TB with one direct run, by the rates
     of the earlier steady-state runs).
  4. Drop it; keep known order and static pinning.
- **Recommendation (mine, not a decision):** alternative 1, with
  alternative 2 beside it since it costs no storage traffic. By the
  plan's own rule (written before the runs) a hardware test of the
  policy is not proposed while it fails the no-harm criterion. The
  capacity run is needed anyway and gives the premise test for free.
- **Consequences / open:** in the prototype the rule would need the
  read outcome from the clients (with client-side admission the job's
  node reads the file and knows the time; a field in the PUT or a small
  report would carry it). Not designed.
- **Evidence added on 2026-12-02 (afternoon) by
  `2026-12-02-capacity-scaling-runtime-residency`**, which ran
  alternative 1 and, beside it, alternative 2:
  1. **[Observed]** The read outcome is not in the read's time. Under 40
     jobs a read answered from the storage servers' memory takes 276 to
     367 ms (3 ms without load) and overlaps the reads from disk; the
     best threshold is wrong for 60% to 67% of one kind or the other.
     Replayed over the measured reads, the rule's estimator returns a
     reach between 0.002 and 0.82 of the file count depending on the
     threshold. With a threshold that is right without load the rule
     silently becomes known order.
  2. **[Observed, as sums]** The other half of the premise holds: the
     servers keep a file read once for 0.32 to 0.35 of the file count
     in later reads, as the model has it.
  3. **[Simulated]** A refined rule (`exp`: expected saving from a
     learned curve) is better than the rule in 51 of 60 cells and still
     fails the no-harm criterion in 4; one failure (2 jobs, first epoch,
     512 GiB, +38%) is not explained. With read outcomes wrong at the
     measured rates, as independent errors, the rules keep 56% to 94% of
     their saving at 256 GiB.
  4. **[Observed]** At 64 GiB on the equal read path the capacity model
     was right for both existing policies. But the policy that left more
     to the servers' memory (static pinning, 3.7% fewer disk reads per
     sample) was not faster: its disk rate was 4.4% lower. A
     complementary rule leaves still more to the servers' memory, so
     its simulated saving in disk reads (11% to 13% at 256 GiB) is not
     yet a saving in time; the existing policies at 256 GiB have to be
     measured first.
- **Recommendation after that evidence (mine, not a decision):**
  alternative 4 for now. Do not put a complementary rule into the
  prototype: it has no usable signal and is not consistent. Keep the
  classes in the two experiments' directories. If it is taken up again,
  the next step is simulation of an estimator that works on sums with
  references the cache makes itself, in a closed loop, before any
  hardware. **The status stays open until the user decides.**
- **Decided on 2026-12-02 (evening): deferred.** No complementary rule
  is implemented at this stage, in the prototype or in the simulator's
  tracked code. Known order and static pinning stay the policies; see
  D016. Taking it up again needs a new decision of the user.

## D015: The capacity test at 64 GiB runs inside a hard read limit; what follows from it

- **Decision ID:** D015
- **Date:** 2026-12-02
- **Status:** **Decided by the user** for the experiment (task sheet of
  2026-12-02): the minimal hardware experiment (direct BeeGFS 15 min,
  static pinning 30 min, known order 35 min at 64 GiB, 40 emulated jobs,
  both client options) with the time of every client-side BeeGFS read
  recorded; **5.3 TB as the total read limit, preparation and validation
  included, cumulative traffic watched, approval before exceeding it**;
  disk counters on as many storage servers as possible; no further large
  run; a limited refinement of the complementary rule in simulation; no
  such rule in the prototype. **Open:** the next hardware experiment
  (last item).
- **How the limit was kept:** a watchdog read this user's BeeGFS counter
  every 10 s and ended the running run through a stop file in the jobs'
  harness at 5,240 GB. It was needed: known order was ended after 33 of
  its 35 minutes, and the experiment read 5.25 TB.
  **Practice from now on (mine):** every run that can pass an approved
  limit gets this watchdog; analysis and simulations work on local
  copies, so that they add nothing to the counter.
- **Outcome** ([experiments/INDEX.md](experiments/INDEX.md)): the
  capacity predictions hold at 64 GiB for both policies; static pinning
  and known order are equivalent there (460 and 463 samples/s, 1.62 and
  1.68 MB of disk reads per sample); the disks delivered nearly the same
  under both on the equal read path (4.4% apart, known order the higher,
  which cancelled static pinning's saving in disk reads per sample); a
  client cannot tell memory from disk by a read's time under load; the
  refined rule is not consistent.
- **Consequences:**
  1. The model of 2026-12-01 is accepted for planning at capacities
     without measurements, with its known limits (it predicts disk reads
     per sample, not throughput; a run that fills the servers' memory is
     5 points off).
  2. Read times are not used as a residency signal. Sums are (the share
     from throughput; reference classes), as exploration only.
  3. A direct run meant as a reference must start on storage servers
     whose memory already holds the dataset, or be long enough to fill
     it (about 15 minutes at these rates): place it after a cache run.
  4. D014: recommendation changed to "not now" (see there).
- **Open, needs the user's approval:** static pinning (25 min) and known
  order (35 min) at **256 GiB** on the read path of D011, about 4.2 TB:
  the second capacity on one read path (the model: 1.27 and 1.33 MB of
  disk reads per sample, about 600 and 580 samples/s at the disk rate of
  2026-12-02, against 460 at 64 GiB), the lead of known order over
  static pinning that has been open since 2026-11-27, and whether the
  model's bias behind known order at 256 GiB belonged to the old read
  path. This is not the rerun that D012 excludes: the read path, the
  second capacity, and a prediction to test are new. A smaller form
  (static pinning alone, 2.2 TB) answers capacity and not the policy.
  **Revised on 2026-12-02 (evening) in D016:** the user asked for this
  experiment to be planned with durations taken from the earlier time
  series; 4.2 TB is too little (D016).

## D016: Capacity validation at 256 GiB comes next, then GPU training; the complementary rule is deferred

- **Decision ID:** D016
- **Date:** 2026-12-02
- **Status:** **Items 1 to 4 decided by the user** (task sheet "E017",
  2026-12-02, evening). **Item 5 decided by the user on 2026-12-02,
  23:10: option A, a hard limit of 6.5 TB. The series has not been
  started: the conditions for it were not met that night (below).**
- **Problem:** after the capacity test at 64 GiB (D015) three things
  were open: whether a complementary rule goes into the prototype
  (D014), what the next hardware experiment is, and how long its runs
  have to be (the earlier proposal: static pinning 25 min, known order
  35 min, 4.2 TB).
- **Decided:**
  1. D014 is **deferred**: complementary caching is not implemented at
     this stage.
  2. Known order and asynchronous prefetching are kept (the mechanism
     of D009 is unchanged).
  3. No new replacement policy is introduced, and BeeGFS is not
     optimized further.
  4. Priorities: **capacity validation** (64 GiB to 256 GiB on the
     client-side read path: static pinning and known order at 256 GiB,
     the 64 GiB runs of 2026-12-02 as the reference, a short direct
     reference if needed for the storage conditions), **then real GPU
     training**. Run lengths come from the time series of
     `2026-11-25-steady-state-cache-evaluation`; measurements are cycle
     averages where a run oscillates; cumulative traffic is watched; the
     plan and the budget are presented before any launch.
- **What the planning found**
  ([experiments/INDEX.md](experiments/INDEX.md), experiment
  `2026-12-02-capacity-scaling-validation`; no hardware run yet):
  1. **[Observed, 2026-11-26/27, old read path]** Static pinning's
     warm-up is the storage servers' memory adapting to the pinned set:
     within 2% of the final level after 1.24 TB of BeeGFS reads (minute
     19; at 64 GiB on 2026-12-02: 1.32 TB, minute 18). A 25-minute run
     would have reported it 2.2% low. Known order has its first trough
     after 1.11 N requests and then cycles of 0.69 N requests (N =
     524,288); the first whole cycle is already at the level (605.5,
     599.0, 604.0, 600.5 samples/s), and only a window of whole cycles
     gives it.
  2. **[Simulated, with an analytical closure for the rate]** At 256 GiB
     the model has static pinning at 1.27 MB and known order at 1.29 to
     1.30 MB of disk reads per sample (64 GiB, measured: 1.62 and 1.68),
     the two policies within 1% to 2.5% of each other at an equal disk
     rate, and a direct run after the cache runs steady from its second
     minute.
- **Consequences (mine, for the plan):**
  1. Run ends are set by progress, not by a planned time: static
     pinning ends ten minutes after it has read 1.6 TB; known order
     ends after its first trough and two whole cycles (2.56 N requests).
     Each has one conditional extension, taken only if a stability check
     fails and the budget has room.
  2. Order: static pinning, known order, direct (the direct reference
     starts on servers whose memory holds the dataset, D015; known
     order starts from a state the model can follow).
  3. The direct reference (8 minutes, 0.6 to 0.7 TB) is proposed as
     necessary: without it the two days share no configuration, and a
     difference in disk rate between them cannot be told from an effect
     of the capacity.
- **Item 5, the read limit.** Expected 5.2 to 5.5 TB for the base plan
  (static pinning 2.4 to 2.6 TB, known order 2.2 TB, direct 0.6 to 0.7
  TB, preparation 0.05 TB). Options offered: A, 6.5 TB (base plan and
  room for the two conditional extensions), B, 5.7 TB (base plan only),
  C, 5.0 TB (no direct reference). Each is a hard total with the
  watchdog of D015.
  **Decided by the user on 2026-12-02, 23:10: option A, 6.5 TB,
  preparation, validation, and conditional extensions included.** With
  it: complete oscillation cycles for known order; the direct reference
  stays; an extension only when necessary and inside the remaining
  budget; sufficient Slurm time before the start; policies and
  direction unchanged; after this experiment, larger CXL capacity and
  real GPU training.
- **Not started on 2026-12-02 (mine, under that approval):** at 23:11
  to 23:22 three conditions failed. The user's job that holds c28 had
  58 minutes left (the series needs about 1 h 50 min, and the node's
  epilog kills every process of the user on c28 when that job ends).
  Other users were reading 1.65 GB/s from BeeGFS, against 0.01 GB/s
  during the 64 GiB reference runs (answered from the storage servers'
  memory: the monitored disks were idle, so it costs worker threads and
  an unknown part of that memory, not disk time). 17 of the 39 listed client nodes
  were idle (20 needed). **Practice from now on (mine):** the series
  script refuses to start unless the holding job on c28 outlasts the
  series and other users' BeeGFS read rate is below a threshold (0.10
  GB/s by default, my choice); a timed run under a foreign load of that
  size needs a decision of the user.
  The rehearsal alone ran that night as a functional test of the series
  script and passed (48.4 GB, counted against the limit).
- **The user on 2026-12-03 (about 00:55):** the plan and the total of
  6.5 TB stay (the 48.4 GB included); the series waits until the three
  launch conditions hold, preferably at a time with low external
  storage traffic and disk counters on six storage servers; the
  threshold of 0.10 GB/s stays for now, and if the background load
  persists the situation is reported before it is relaxed; no further
  implementation.
- **State on 2026-12-03, 10:30 (mine; reported to the user):** the
  background load persists. In 56 checks from 01:05 to 10:06 other users
  read 0.47 to 1.70 GB/s (median 0.82) and never less than 0.10; the
  jobs of last night ended and new 12-hour jobs read in their place
  (limits up to 22:05 today). The reads are answered from the storage
  servers' memory (data disks idle on the five servers looked at); the
  active file lists bound the foreign hot set at a third to a half of
  the servers' memory, not measured. The threshold is unchanged and no
  run was made. **Decided by the user (2026-12-03, about 11:55): keep
  waiting at 0.10 GB/s** for a window with Slurm time, client nodes, and
  disk monitoring coverage; if none comes by the morning of 2026-12-04,
  the conditions are reported again before the threshold is relaxed;
  no additional experiment, replacement mechanism, or storage
  optimization in the meantime. The priority is the capacity comparison
  under comparable storage conditions.
- **After it:** real GPU training through the cache (priority 4 of the
  roadmap) is planned next; it is not designed here.
