# usage: python scripts/dt_coloring_formulas.py <PRISM MDP> [tree depth]
import sys

import stormpy
import z3

import paynt.dt
import paynt.model.model_builder
import paynt.utils.coloring

MODEL_PATH = sys.argv[1] if len(sys.argv) > 1 else "models/tests/dt-maze/sketch.templ"
DEPTH = int(sys.argv[2]) if len(sys.argv) > 2 else 1

program = stormpy.parse_prism_program(MODEL_PATH, prism_compatibility=True)
mdp = paynt.model.model_builder.ModelBuilder.from_prism(program)

# the decision trees of the given depth as a general coloring of the MDP's choices
factory = paynt.dt.DtColoredMdpFactory(mdp)
colored_mdp = factory.reset_tree(DEPTH, general=True)
coloring = colored_mdp.coloring
space = colored_mdp.parameter_space
# the factory adds a don't-care action to the relevant states, so this MDP has more choices than the input one. This is not needed in general but we use it for this coloring I can explain later if you are interested.
model = colored_mdp.underlying_mdp
row_groups = model.nondeterministic_choice_indices

print(f"{model.nr_states} states, {model.nr_choices} choices, {space.num_parameters} parameters")
print("parameter space:")
print(space)
print()
# the formulas use option indices, not the labels printed above: V_0 == 1 is the second option of V_0
domains = paynt.utils.coloring.parameter_space_formula(space)
print("the domains of the parameters:")
print(domains)
print()

# the colors of the choices of the first relevant state (a state with a single action is irrelevant: its first choice is True, the others False)
relevant = [state for state in range(model.nr_states) if factory.state_is_relevant_bv[state]]
for state in relevant[:1]:
    for choice in range(row_groups[state], row_groups[state + 1]):
        action = factory.action_labels[factory.choice_to_action[choice]]
        print(f"state {state}, choice {choice} ({action}): {paynt.utils.coloring.choice_formula(coloring, choice, space)}")
print()

# all of them: [paynt.utils.coloring.choice_formula(coloring, choice, space) for choice in range(model.nr_choices)]

# a tree that makes a given choice: solve its color together with the domains
choice = row_groups[relevant[1]]
solver = z3.Solver()
solver.add(domains, paynt.utils.coloring.choice_formula(coloring, choice, space))
if solver.check() == z3.sat:
    variables = paynt.utils.coloring.parameter_variables(space)
    tree = space.construct_assignment([solver.model().eval(variable, model_completion=True).as_long() for variable in variables])
    print("one possible assignment of parameters that respects the coloring of the given choice:")
    print(f"a tree making choice {choice}: {tree}")
    print()

# two choices of the same state are never enabled together: every assignment enables exactly one choice per state
state = relevant[1]
first, second = row_groups[state], row_groups[state] + 1
solver = z3.Solver()
solver.add(domains, paynt.utils.coloring.choice_formula(coloring, first, space), paynt.utils.coloring.choice_formula(coloring, second, space))
print(f"choices {first} and {second} of state {state} together: {solver.check()}")

