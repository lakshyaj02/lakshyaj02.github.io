Systems
Understanding Traditional Inference
What search engines and databases can teach us about tail latency, admission control, and fairness in LLM serving.
The industry has moved at lightning speed to optimize AI workloads and serve LLMs to millions of users. That got me thinking about traditional inference serving — mainly database lookups, web searches and running lightweight ML models (is that even a thing anymore?). Those were the workloads the industry obsessed over since the dot-com boom, right up until Sam Altman tweeted about [ChatGPT](https://openai.com/index/chatgpt/).

Looking back, though, those decades weren't wasted: the exact same systems principles we built for search and databases are quietly doing the heavy lifting behind modern LLM serving today.

To understand how far we’ve come since the dot-com boom, look at Google Search. Everyone assumed AI chatbots would kill it. Instead, Google still accounts for [roughly 90% of search engine referrals worldwide](https://gs.statcounter.com/search-engine-market-share/worldwide), even as its own [Gemini app reached a billion monthly users](https://blog.google/innovation-and-ai/products/gemini-app/one-billion-monthly-users/) and AI summaries made their way into Search.

## The Tail at Scale

Large services need to be predictably responsive, even when some of their components are slow. Jeff Dean and Luiz André Barroso call this **tail tolerance** in [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/).

If one query hits 100 servers and needs every response, even a 1% chance of a slow response from each server means the overall request is slow more than half the time. Assuming independent delays, the probability is **1 − 0.99¹⁰⁰ ≈ 63.4%**.

<div class="flow"><span>Search query</span> → <span>Fan out to shards</span> → <span>Merge results</span> → <span>Respond</span></div>

For a read that’s safe to duplicate, we can send a second copy to another replica when the first is slow and take whichever response arrives first. This technique is known as **hedging**. Waiting until the 95th percentile of the expected latency before issuing a hedge limits the extra work.

An alternative is to probe the remote queues and send the request to the least loaded server. This can be less effective since these workloads can change in milliseconds and request times can be difficult to estimate due to underlying system and hardware variability.

We are not only bottlenecked by hardware, but also by data topology. Static assignment of a partition of data is not sufficient since the performance of underlying machines is not constant, and outliers in the assignment of items to partitions can cause data-induced load imbalances. Imagine assigning 20 micro-partitions to each machine. A machine can now shed roughly 5% of its data at a time, assuming equal partition sizes. Moving one of those partitions takes about a twentieth of the time it would take to move the entire shard at the same transfer rate.

One could enhance this algorithm by adding a prediction layer that decides which hotspot partitions likely cause load imbalances and replicate them across multiple machines without having to move the requests across micro-partitions. This algorithm would of course be influenced by various factors such as geography, trends and language.

What happens when we want to serve an untested code path? Canary requests enable this by sending a request to the root server, which passes it on to one or two leaf servers. They also guard against poison-pill queries (rare inputs that trigger a latent bug and would otherwise crash every leaf server at once). The remaining servers are only queried when the root gets a successful response.

We now have a good sense of the edge cases to think about when serving search queries. What happens when the bottleneck is the database itself?

## Database Query and Admission Control

When searching terabytes of data, lookups need to be almost instantaneous. But a database doesn’t know the exact cost of a query before execution. One approach is to estimate it from the query plan and the historical behavior of queries with that shape.

**Admission control** decides whether the system can take on that work. During traffic spikes, even a few expensive analytical queries can exhaust resources, crowd out other tenants, and trigger retry storms.

<div class="flow"><span>Classify</span> → <span>Estimate cost</span> → <span>Check budget</span> → <span>Admit, queue, throttle, or reject</span></div>

### A Leaky Bucket in Action

A leaky bucket needs just two stored values — how full it was the last time someone looked and when that happened.

Suppose a database assigns a tenant a bucket with a capacity of 100 cost units 
and a drain rate of 10 units per second. No background timer is needed. 
The system only checks the two stored values as a query arrives.

Imagine the bucket's last recorded state was 80 units full at 12:00:00. 
Two seconds later, at 12:00:02, a sudden burst of two queries hits:

1. Calculate the leak: In 2 seconds at 10 units/sec, 20 units have drained. 
The current level drops from 80 to 60 units.

2. Query A arrives (estimated cost: 35 units): Adding 35 brings the bucket 
to 95 units — under the 100-unit cap. The query is admitted, and the 
state updates to (95 units, 12:00:02).

3. Query B arrives immediately after (estimated cost: 20 units): Adding 20 
would push the bucket to 115 units, overflowing the cap. 
Admission Control rejects (or throttles) Query B, protecting the database 
until the bucket drains enough to make room.

Admission control can also use concurrency limits, bounded queues, token buckets, cost-based gating, priority scheduling, and load shedding.

This brings us back to our basic software engineering principles of understanding how token buckets, priority queues and load shedding in a production proxy work.

## Database Optimization Strategies

Once a query gets past admission control, the final action, which is the lookup, also needs to be highly optimized when dealing with millions of queries. There is endless literature on this topic (by itself this can be a whole dissertation topic), but I am picking out some of the most impactful strategies and likening each of them to concepts we now use heavily in production inference systems. It's a useful lens: traditional serving and LLM serving are often solving the exact same bottlenecks in new clothes.

**Data structures.** Choosing between a B-tree and an LSM-tree means thinking about the balance of reads and writes. In inference, the choice of data structure also depends on the workload. [PagedAttention in vLLM](https://arxiv.org/abs/2309.06180) manages KV cache memory in blocks to reduce fragmentation. [RadixAttention in SGLang](https://arxiv.org/abs/2312.07104) uses a radix tree to find reusable prompt prefixes.

**Caching.** Redis and Memcached help avoid repeated database work. Prefix caching skips prefill for an identical prompt prefix. Semantic caching goes further by reusing an answer for a similar query when the application can tolerate that approximation.

**Denormalization.** A database can store a precomputed result to avoid repeated joins. An agent can similarly keep a ready-to-use summary of its state instead of rebuilding context from the full history on every step.

**Sharding.** Databases distribute data across servers. Tensor and pipeline parallelism distribute a model across GPUs. Unlike a lookup that may touch just one shard, a single token can require all the GPUs to communicate.

**Event sourcing.** Recording state changes as events makes it possible to reconstruct a system’s history. An agent can log prompts, tool calls, results, and state transitions to resume a long-running workflow.

**Replication.** Read replicas take traffic off the primary database. In inference, keeping copies of frequently reused KV cache blocks on other workers can make a new worker useful sooner, at the cost of extra memory and transfer bandwidth.

**Availability.** When scaling down an inference service, we can stop admitting new requests to a departing worker, reroute incoming traffic, and let active generations finish. This is graceful draining, a different problem from the consistency and availability trade-off during a network partition.



## Multi-resource Fairness

When running agentic workloads, we use resources across CPUs, GPUs, memory bandwidth, disk I/O and network bandwidth simultaneously. This shift from single resource (like CPU time) to heterogeneous resources introduces various principles to monitor usage. [Dominant Resource Fairness (DRF)](https://www.usenix.org/legacy/event/nsdi11/tech/full_papers/Ghodsi.pdf) generalizes max-min fairness by considering each user’s largest share of any resource. If I use 10% of the CPU capacity and 40% of the GPU capacity, my dominant share is 40%. Under its standard assumptions, DRF provides sharing incentives, strategy-proofness, envy-freeness, and Pareto efficiency.

GPUs complicate fairness. The basic DRF model assumes divisible resources and fixed resource requirements per task. In disaggregated inference, prefill and decode can have very different resource demands.

1. **Hardware choice.** A scheduler can sometimes substitute one accelerator type for another, but the resulting throughput depends on the workload.

2. **Gang scheduling.** CPU time can be sliced. A model split across several GPUs may need all of them available together.

3. **Topology.** Fair schedulers must account for interconnects such as NVLink and inter-node InfiniBand, as well as KV cache placement across memory tiers.

4. **Timescale.** A training run can last days or weeks. Inference schedulers may need to make a new batching decision every few milliseconds. Scheduling overhead that looks negligible during training can become a visible pause between tokens.

### Training vs. Inference Fairness at a Glance

| Dimension | Training | Interactive inference |
|---|---|---|
| Unit of work | Job or training step | Request or token |
| Scheduling decision | Allocate workers to jobs | Admit requests and form batches |
| State to preserve | Parameters and optimizer state | KV cache and generation state |
| What users notice | Time to completion | Time to first token and gaps between tokens |

## What’s Next?

Moving forward, I'll walk through the fundamentals of LLM inference and look at how the largest inference providers are squeezing every ounce of performance out of GPUs while keeping costs low. This is an exciting journey for me as well — I hope you come along for the ride!
