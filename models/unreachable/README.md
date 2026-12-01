# Sketches whose quotient is much larger than what the members reach

Each sketch here is a PRISM DTMC with holes. Its quotient (`colored_mdp.underlying_mdp`) contains many states that no member reaches. A
member is one assignment of the holes, i.e. a color-consistent policy. The task is to detect these states without enumerating the members.

## When it happens

The quotient picks the hole values anew in every state, but within one transition every hole has a single value. Two consequences:

- A hole used several times in **one** transition is used consistently even in the quotient. For example, servers that all set their
  frequency in one synchronized step all read the same hole value, and no state is excluded.
- A state is reached by no member only if reaching it needs the same hole to take **two different values in two different states** of a
  path, and the state still carries evidence of both uses.

Storing a hole value once is not enough, because each value is some member. The value has to be stored, or acted on, several times.

The quotient is built with the property, and Storm does not explore beyond target states. So all counts below are relative to the
property in `sketch.props`.

## Models

| model | why states are unreachable | scale with |
|---|---|---|
| `rollout` | Nodes are updated at different times and each stores the configuration value `V` it installed, so all updated nodes share one value. | `generate.py N K` |
| `dvfs` | Identical servers take turns setting their frequency from their load with one shared policy `F{l}`. Servers that decided with the same load run at the same frequency. | `generate.py N L K` |
| `replicas` | Replicas of one finite-state controller (memory update `M_m_e`) take turns reading the same input bits, so the running replicas always hold the same memory. | `generate.py N S T` |
| `routing` | A routing table `R{c}` sends every job of class `c` to one queue. The queues count their jobs per class, so a class never sits in two queues. | `generate.py Q C B J` |
| `tool-wear` | Job type `j` uses tool `T{j}` and every use may wear it. With fewer job types than tools, at most that many tools ever wear. | `generate.py K J W JOBS` |
| `aliased-room` | The robot sees only the walls next to it and moves deterministically, so it crosses the room's interior only along straight lines. Only the walls and the ring of cells next to them are reached: 8N−16 of N² cells. Nothing is stored. | `const int N` in the sketch |

Each folder has `sketch.templ` and `sketch.props`. The sketch is the default size, written by `generate.py` with no arguments:
`python generate.py 7 4 > sketch.templ`. AR solves every default sketch within seconds.

## Sizes

Exact counts, made by enumerating all members (`count_reachable.py`). The first row of each model is the default size.

| model | size | members | quotient states | reached by some member | excluded |
|---|---|---|---|---|---|
| rollout | N=5, K=4 | 4 | 3,125 | 125 | 96% |
| rollout | N=7, K=4 | 4 | 78,125 | 509 | 99.3% |
| rollout | N=8, K=3 | 3 | 65,536 | 766 | 98.8% |
| dvfs | N=4, L=3, K=3 | 27 | 32,481 | 19,239 | 41% |
| dvfs | N=3 | 27 | 2,835 | 2,241 | 21% |
| dvfs | N=5 | 27 | 353,079 | 149,919 | 58% |
| replicas | N=3, S=3, T=2 | 729 | 1,210 | 503 | 58% |
| replicas | N=4 | 729 | 6,315 | 1,610 | 75% |
| replicas | N=5 | 729 | 29,850 | 4,060 | 86% |
| routing | Q=2, C=3, B=2, J=6 | 8 | 7,994 | 3,380 | 58% |
| routing | Q=3 | 27 | 44,684 | 8,903 | 80% |
| routing | C=4, J=8 | 16 | 99,965 | 27,234 | 73% |
| tool-wear | K=5, J=2, W=3, JOBS=8 | 25 | 5,097 | 1,613 | 68% |
| tool-wear | K=7 | 49 | 23,993 | 3,113 | 87% |
| tool-wear | K=6, J=3 | 216 | 17,179 | 9,451 | 45% |
| aliased-room | N=8 | 262,144 | 64 | 48 | 25% |
| aliased-room | N=16 | 262,144 | 256 | 112 | 56% |
| aliased-room | N=32 | 262,144 | 1,024 | 240 | 77% |

`python count_reachable.py <sketch> <props>` gives the ground truth for any size, but its cost grows with the number of members times the
size of the quotient (aliased-room N=32 takes 90 s).

## Existing benchmarks with the same effect

- `archive/cav21-paynt/herman/custom`: 158 of 289 states unreachable.
  - Each process stores `MxxA` after flipping 0 and `MxxB` after flipping 1, and the processes flip one after another.
- `archive/cav21-paynt/herman` (5 processes): 12,952 of 18,753 unreachable.
- `archive/cav21-paynt/dpm`: 1,638 of 19,606 unreachable.
- `archive/cav23-saynt/grid-large-10-5` (memoryless observation-based policies): 55 of 100 unreachable.
