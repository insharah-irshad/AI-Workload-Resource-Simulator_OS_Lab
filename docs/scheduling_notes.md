# CPU Scheduling Notes

**Author:** Ashweena Khurram

The CPU scheduler decides which job runs, and for how long. A smaller priority number means a higher priority.

## Example jobs

| Job | Arrival | Burst | Priority |
|---|---|---|---|
| P1 | 0 | 5 | 2 |
| P2 | 1 | 3 | 3 |
| P3 | 2 | 8 | 1 |
| P4 | 3 | 6 | 4 |

- **Waiting time** = finish time - arrival - burst
- **Turnaround time** = finish time - arrival
- **Response time** = first start - arrival

## 1. FCFS (First Come First Served)

**Idea:** Jobs run in the order they arrive.

`| P1 0-5 | P2 5-8 | P3 8-16 | P4 16-22 |`

- **Average waiting:** 5.75
- **Good:** very simple, no starvation.
- **Bad:** convoy effect, short jobs wait behind a long one.
- **AI workloads:** an inference request can get stuck behind a training job.

## 2. SJF (Shortest Job First)

**Idea:** The ready job with the smallest burst runs first.

Non-preemptive: `| P1 0-5 | P2 5-8 | P4 8-14 | P3 14-22 |` (average waiting 5.25)

Preemptive (SRTF): `| P1 0-1 | P2 1-4 | P1 4-8 | P4 8-14 | P3 14-22 |` (average waiting 5.00)

- **Good:** low average waiting time.
- **Bad:** long jobs can starve. A real OS does not know the burst time in advance.
- **AI workloads:** good for inference, bad for training.

## 3. Priority Scheduling

**Idea:** The ready job with the best priority runs first.

`| P1 0-5 | P3 5-13 | P2 13-16 | P4 16-22 |`

- **Average waiting:** 7.00
- **Good:** important jobs go first.
- **Bad:** low priority jobs can starve. **Aging** fixes this by slowly raising the priority of waiting jobs. Our simulator does not implement aging.
- **AI workloads:** inference has priority 1, training and batch have priority 4.

## 4. Round Robin (quantum = 2)

**Idea:** Each job runs for at most one quantum, then goes to the back of the queue. New arrivals enter the queue before the job that was just stopped.

`| P1 0-2 | P2 2-4 | P3 4-6 | P1 6-8 | P4 8-10 | P2 10-11 | P3 11-13 | P1 13-14 | P4 14-16 | P3 16-18 | P4 18-20 | P3 20-22 |`

- **Average waiting:** 9.75
- **Good:** every job starts quickly (low response time).
- **Bad:** many context switches. A very large quantum behaves like FCFS.
- **AI workloads:** fair for a mixed server.

## Comparison on the example jobs

| Algorithm | Avg waiting | Avg turnaround | Avg response | Context switches |
|---|---|---|---|---|
| FCFS | 5.75 | 11.25 | 5.75 | 3 |
| SJF | 5.25 | 10.75 | 5.25 | 3 |
| SJF preemptive | 5.00 | 10.50 | 4.25 | 4 |
| Priority | 7.00 | 12.50 | 7.00 | 3 |
| Round Robin (q=2) | 9.75 | 15.25 | 2.00 | 11 |

## Comparison on AI workloads

10 jobs, seed 42, round robin quantum 4, **CPU only** (memory limits are not applied, so the dashboard numbers can differ).

| Algorithm | Avg waiting | Inference avg waiting | Avg response | Context switches |
|---|---|---|---|---|
| FCFS | 61.2 | 48.5 | 61.2 | 9 |
| SJF | 26.1 | 6.25 | 26.1 | 9 |
| Priority | 35.5 | 7.25 | 35.5 | 9 |
| Round Robin | 50.7 | 11.75 | 11.0 | 38 |

## Conclusion

- **SJF** gives the lowest average waiting time.
- **Round Robin** gives the fastest first response.
- **FCFS** is the worst for inference.
- For a server with many inference requests and a few training jobs, **Priority** is a practical choice: inference waits little, and no burst time prediction is needed. Aging would be needed to protect training jobs.

## Linux `nice` demo

Three busy processes compete for one CPU core. On our Ubuntu machine: nice 0 got 69.8%, nice 5 got 22.9%, nice 10 got 7.3%. A lower nice value means a higher priority. A normal user can raise nice but cannot lower it.
