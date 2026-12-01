# python count_reachable.py <sketch> <props>: states of the quotient vs states reached by at least one member, by enumerating all members
import itertools
import json
import sys
import time

import paynt.parser.sketch

if len(sys.argv) != 2:
    print("please provide path argument e.g. models/unreachable/aliased-room")
    sys.exit(1)

filepath = sys.argv[1]
print(f"Path: {filepath}")

MODEL_PATH = filepath + "/sketch.templ"
PROPS_PATH = filepath + "/sketch.props"

t0 = time.time()
factory, task = paynt.parser.sketch.Sketch.load_sketch(MODEL_PATH, PROPS_PATH)
colored_mdp = factory.build()
mdp, space, coloring = colored_mdp.underlying_mdp, colored_mdp.parameter_space, colored_mdp.coloring
n, rg, init = mdp.nr_states, list(mdp.nondeterministic_choice_indices), mdp.initial_states[0]
succ = [[e.column for e in mdp.transition_matrix.get_row(c) if e.value != 0] for c in range(mdp.nr_choices)]
build_time = time.time() - t0

union = bytearray(n)
members = 0
largest = 0
for combination in itertools.product(*[space.parameter_options(p) for p in range(space.num_parameters)]):
    members += 1
    enabled = bytearray(mdp.nr_choices)
    for c in coloring.selectCompatibleChoices(space.construct_assignment(combination).native):
        enabled[c] = 1
    seen = bytearray(n)
    seen[init] = 1
    stack = [init]
    count = 1
    while stack:
        s = stack.pop()
        for c in range(rg[s], rg[s + 1]):
            if enabled[c]:
                for t in succ[c]:
                    if not seen[t]:
                        seen[t] = 1
                        count += 1
                        stack.append(t)
    largest = max(largest, count)
    for s in range(n):
        if seen[s]:
            union[s] = 1
print(
    json.dumps(
        {
            "sketch": sys.argv[1],
            "parameters": space.num_parameters,
            "members": members,
            "quotient_states": n,
            "quotient_choices": mdp.nr_choices,
            "union_states": sum(union),
            "largest_member": largest,
            "build_s": round(build_time, 1),
            "total_s": round(time.time() - t0, 1),
        }
    ),
    flush=True,
)
