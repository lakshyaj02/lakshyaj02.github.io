Systems
Understanding Traditional Inference
The industry has moved at lightning speed to optimize AI workloads and serve LLMs to millions of users.
<p>The industry has moved at lightning speed to optimize AI workloads and serve LLMs to millions of users. That got me thinking about traditional inference serving — mainly database lookups, web searches and running lightweight ML models (is that even a thing anymore?). Those were the workloads the industry obsessed over since the dot-com boom, right up until Sam Altman tweeted about ChatGPT.</p>

<p>Looking back, though, those decades weren’t wasted: the exact same systems principles we built for search and databases are quietly doing the heavy lifting behind modern LLM serving today.</p>

<figure><a href="https://miro.medium.com/v2/resize:fit:720/format:webp/1*7OJ_KwaUQYUGyuKqx9vipQ.png"><img width="699" height="259" src="https://miro.medium.com/v2/resize:fit:720/format:webp/1*7OJ_KwaUQYUGyuKqx9vipQ.png" alt="The famous tweet"></a><figcaption>The famous tweet</figcaption></figure>

<p>The only way we can try to grasp the depth of how mankind has progressed since the dot com boom is by understanding the path laid down before this. And one major leap that comes to mind is Google’s search services. To understand how far we’ve come since the dot-com boom, look at the engine that organized the entire internet: Google Search. Everyone assumed AI chatbots would kill it. Instead, Search quietly surged past <strong>$250 billion</strong> a year — proving that people didn’t abandon Google for AI-generated answers. Google still holds nearly 90% of traditional search engine referral share, grew its own Gemini app to 1 billion users, and baked AI summaries directly into Search.</p>

<h2>Tail at Scale</h2>

<p>Large services need to be predictably responsive — this behavior is known as <strong>tail-tolerance for brevity</strong>. Jeff Dean (previously at Google, now CEO and co-founder of <a href="https://www.discoveryloop.com/">Discovery Loop</a>) and Luiz André Barroso’s <a href="https://dl.acm.org/doi/pdf/10.1145/2408776.2408794">article</a> covers this in detail.</p>

<p>Most web services operate on read-only and loosely consistent datasets. If one query hits 100 servers, even a 1% chance of a slow server means the overall request is slow more than half the time — makes the rest of the section land much harder. When experiencing a brief delay in serving the request, the same request can be routed to multiple replicas. This technique is known as <strong>hedging</strong>. There is however a penalty with the extra work that is performed when hedging, which can be capped by waiting for the 95th percentile of the expected latency before issuing the hedged requests.</p>

<p>An alternative is to probe the remote queues and send the request to the least loaded server. This is however less effective since these workloads can change in milliseconds and request times can be difficult to estimate due to underlying system and hardware variability.</p>

<p>We are not only bottlenecked by hardware, but also by data topology. Static assignment of a partition of data is not sufficient since the performance of underlying machines is not constant, and outliers in the assignment of items to partitions can cause data-induced load imbalances. Google creates <strong>20x more micro-partitions than physical machines</strong> where machines can shed load in 5% increments in 1/20th of the time a system with a one-to-one mapping of partitions to machines would otherwise take.</p>

<p>One could enhance this algorithm by adding a <strong>prediction layer</strong> that decides which hotspot partitions likely cause load imbalances and replicate them across multiple machines without having to move the requests across micro-partitions. This algorithm would of course be influenced by various factors such as geography, trends and language.</p>

<p>What happens when we want to serve an untested code path? Canary requests enable this by sending a request to the root server, which passes it on to one or two leaf servers. They also guard against <strong>poison-pill queries</strong> (rare inputs that trigger a latent bug and would otherwise crash <em>every</em> leaf server at once). The remaining servers are only queried when the root gets a successful response.</p>

<p>We now have a good sense of the scale and the types of edge cases one has to think about when serving search queries. Ultimately, all these requests are run on databases, and the question remains, what goes on behind the scenes?</p>

<h2>Database Query and Admission Control</h2>

<p>When searching terabytes of data, lookups need to be almost instantaneous. <a href="https://planetscale.com/blog/leaky-buckets-in-software-explained">Leaky buckets</a> are a very cheap stateful software object that hold two values — (1) how full the bucket was the last time someone looked and (2) when the last lookup was. Hardware, OS, applications and databases benefit from this piece of software. Since a database does not know the cost of a query before execution, <strong>Traffic Control</strong> estimates its cost based on the query plan and the historical behavior of queries with that shape.</p>

<p>When Traffic Control tells us that work can’t proceed, <strong>Admission Control</strong> steps in with the help of <strong>leaky buckets</strong>. This is necessary when there are sudden traffic spikes and poorly written analytical queries causing cascading failures. In a high traffic low-latency system, we have to prioritize reducing resource exhaustion, isolating noisy neighbors and avoiding retry storms, which can in turn perpetuate this cycle.</p>

<pre>A Leaky Bucket in Action

Suppose a database assigns a tenant a bucket with a capacity of 100 cost units 
and a drain rate of 10 units per second. No background timer is needed, 
the system only checks the two stored values as a query arrives.

Imagine the bucket’s last recorded state was 80 units full at 12:00:00. 
Two seconds later, at 12:00:02, a sudden burst of two queries hits:

1. Calculate the leak: In 2 seconds at 10 units/sec, 20 units have drained. 
The current level drops from 80 to 60 units.

2. Query A arrives (estimated cost: 35 units): Adding 35 brings the bucket 
to 95 units—under the 100-unit cap. The query is admitted, and the 
state updates to (95 units, 12:00:02).

3. Query B arrives immediately after (estimated cost: 20 units): Adding 20 
would push the bucket to 115 units, overflowing the cap. 
Admission Control rejects (or throttles) Query B, protecting the database 
until the bucket drains enough to make room.</pre>

<p>Admission control exercises itself through mechanisms like <em>concurrency, queue limits, leaky buckets, token buckets, cost-based gating, priority scheduling </em>and<em> load shedding</em>. Once a request is sent in, it passes through a classification filter, cost estimation check, budget check (using the aforementioned tools) and the final action (admit, queue, throttle or reject) is decided.</p>

<p>This brings us back to our basic software engineering principles of understanding how token buckets, priority queues and load shedding (in a proxy in production) work.</p>

<figure><a href="https://miro.medium.com/v2/resize:fit:640/format:webp/1*knt3JIZbD9YrOHFjkmCl4g.jpeg"><img width="416" height="312" src="https://miro.medium.com/v2/resize:fit:640/format:webp/1*knt3JIZbD9YrOHFjkmCl4g.jpeg" alt="Image depicting a traditional search workload"></a><figcaption>Image depicting a traditional search workload</figcaption></figure>

<h2>Database Optimization Strategies</h2>

<p>Once a query gets past admission control, the final action, which is the lookup, also needs to be highly optimized when dealing with millions of queries. There is endless literature on this topic (by itself this can be a whole dissertation topic), but I am picking out some of the most impactful startegies and likening each of them to concepts we now use heavily in production inference systems. It’s a useful lens: traditional serving and LLM serving are often solving the exact same bottlenecks in new clothes.</p>

<ol>

<li>Using specific database indices like B-Tree, LSM-Tree to speed up reads vs. writes. This is reminiscent of different Engines for inference, vLLM with the <em>PagedAttention </em>(minimizing memory fragmentation for general serving) and SGLang with the <em>RadixAttention </em>(using a radix tree to aggressively reuse shared prompt prefixes)  architectures.</li>

<li>Redis or Memcached in databases can be compared to <em>prefix caching</em> and <em>semantic caching</em> (avoiding redundant prefill or generation for repeated queries).</li>

<li>Deciding between normalized databases and denormalization for high read performance can be extrapolated to query optimization for agentic tasks.</li>

<li>Distributing data across multiple servers to handle loads by horizontal scaling and sharding. This can be likened to <em>tensor or pipeline parallelism</em>, where a single model’s weights are sharded across multiple GPUs.</li>

<li>Treating state changes as events instead of just current state, i.e., event sourcing, which aids in scalability and replaying the system state. <em>Agentic execution logs</em> require storing every prompt, tool call, and state transition as an immutable log so long-running agent workflows can be replayed or resumed.</li>

<li>Setting up read-only nodes for scaling traffic away from the main write node. Storing KV cache replicas across nodes’ local memory before scaling, ensuring warm state stays available with zero downtime during scaling.</li>

<li>Deciding trade-offs between strong consistency and high availability (CAP Theorem) when scaling. In case of worker replica scaling down, in-progress requests could potentially be lost. For production-level inference systems, we prioritize graceful draining and request rerouting so in-progress generations aren’t dropped.</li>

</ol>

<figure><a href="https://miro.medium.com/v2/resize:fit:720/format:webp/1*jWiz6xYCsYU1iuqPya5ENA.jpeg"><img width="680" height="382" src="https://miro.medium.com/v2/resize:fit:720/format:webp/1*jWiz6xYCsYU1iuqPya5ENA.jpeg" alt="Traffic Control -&gt; Admission Control -&gt; Action Decision"></a><figcaption>Traffic Control -&gt; Admission Control -&gt; Action Decision</figcaption></figure>

<h2>Multi-resource Fairness</h2>

<p>When running agentic workloads, we use resources across CPUs, GPUs, memory bandwidth, disk I/O and network bandwidth simultaneously. This shift from single resource (like CPU time) to heterogeneous resources introduces various principles to monitor usage. DRF (Dominant Resource Fairness) generalizes max-min fairness for this very case. DRF provides sharing incentives, strategy-proofness, envy-freeness and Pareto efficiency. For long running workloads on het-compute with varying times to completion such metrics become very important, and we can derive our understanding directly from what has already been established on production systems for such cases.</p>

<p>GPUs however complicate fairness since they break the very basic DRF assumption, which equalizes <em>dominant resource shares</em> under the assumption that resources are <strong>divisible</strong> and <strong>workloads have uniform, predictable demand</strong>. This is not possible for inference workloads, especially when serving disaggregated models, where prefill and decode cannot be treated equally.</p>

<p>i. Standard DRF assumes resources cannot be swapped — modern schedulers however can model hardware interchangeability across different accelerator types. Efficiency can be achieved without violating fairness.</p>

<p>ii. Inference workloads do not provide much flexibility in terms of gang scheduling and divisibility — CPU threads can be sliced but whole GPUs are often indivisible.</p>

<p>iii. Fair schedulers must take into account topology and interconnects (NVLink vs Inter-node Infiniband) and KV Cache allocation across multiple tiers of memory.</p>

<p>iv. Runtimes for inference are within milliseconds to seconds, whereas training is longer (days or weeks, depending on the scale). Traditional fair schedulers aren’t built for sub-second scheduling overhead, which leads us to treat fairness in inference and training workloads differently.</p>

<h2>Training vs Inference Fairness at a Glance</h2>

<figure><a href="https://miro.medium.com/v2/resize:fit:720/format:webp/1*U8uEOCMa4Kvssrbodb8uzg.png"><img width="680" height="336" src="https://miro.medium.com/v2/resize:fit:720/format:webp/1*U8uEOCMa4Kvssrbodb8uzg.png" alt="Comparison model for fairness between inference and training"></a><figcaption>Comparison model for fairness between inference and training</figcaption></figure>

<h2>What’s next?</h2>

<p>Moving forward, I’ll walk through the fundamentals of LLM inference and look at how the largest inference providers are squeezing every ounce of performance out of GPUs while keeping costs low. This is an exciting journey for me as well — I hope you come along for the ride!</p>
