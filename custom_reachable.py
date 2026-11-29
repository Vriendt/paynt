import paynt.parser.sketch
import sys
import z3
import custom_infeasible
import time
import random
import stormpy

import payntbind
import paynt.colored_mdp
import paynt.dt._utils
import paynt.model.model_builder
import paynt.parameter_space.parameter_space
import paynt.synthesizer.synthesizer
import paynt.task
from paynt.utils.coloring_builder import ColoringBuilder

if len(sys.argv) != 2:
    print("please provide path argument from directory models e.g. thijs/G_Reach")
    sys.exit(1)

filepath = sys.argv[1]
print(f"Path: {filepath}")

MODEL_PATH = "models/" + filepath + "/sketch.templ"
PROPS_PATH = "models/" + filepath + "/sketch.props"

DEPTH = 1

program = stormpy.parse_prism_program(MODEL_PATH, prism_compatibility=True)
properties = stormpy.parse_properties(open(PROPS_PATH).read(), program)
task = paynt.task.SynthesisTask(properties)
mdp = paynt.model.model_builder.ModelBuilder.from_prism(program, task.specification)

variable_names, valuations = paynt.dt._utils.get_state_valuations(mdp)

def set_colors():
  SAME_MOVE = [(0, 0), (0, 1)]  # (x, y) of the two cells that play the same move
  COLUMN = 4  # the column that plays up below the row H and left from H on
   
  # the choices of state s are row_groups[s], ..., row_groups[s + 1] - 1
  row_groups = mdp.nondeterministic_choice_indices
  # the values of the model's variables in every state, and the action (an index into action_labels) of every choice
  variable_names, valuations = paynt.dt._utils.get_state_valuations(mdp)
  action_labels, choice_to_action = payntbind.synthesis.extractActionLabels(mdp)
  moves = ["up", "right", "down", "left"]

  # the parameters and their options; in the formulas a parameter's value is the index of its option
  space = paynt.parameter_space.parameter_space.ParameterSpace()
  space.add_parameter("same", moves)
  space.add_parameter("H", ["0", "1", "2", "3", "4"])

  # the builder collects the colors of the choices of this MDP; it needs only the number of parameters, not the space itself
  builder = ColoringBuilder(row_groups, space.num_parameters)
  # one z3 integer variable per parameter, to write the colors with
  same, H = builder.parameters
  # A data column gives a value to every state (state_column) or to every choice (choice_column). In a color it stands for the value of the state or the
  # choice whose color is being evaluated, so one formula can color the choices of many states: here y is the row of the choice's state, and move is the
  # index of the choice's move in moves (-1 for the other actions).
  y = builder.state_column([valuation[variable_names.index("y")] for valuation in valuations])
  move = builder.choice_column([moves.index(action_labels[action]) if action_labels[action] in moves else -1 for action in choice_to_action])

  # A template is a formula over the parameters and the data columns, translated once; color() then attaches it to any number of choices. A choice is enabled
  # under an assignment of the parameters iff its template holds there, with the data of that choice and its state.
  same_move = builder.template(move == same)
  up_then_left = builder.template(z3.Or(z3.And(y < H, move == moves.index("up")), z3.And(y >= H, move == moves.index("left"))))
  for state in range(mdp.nr_states):
      position = (valuations[state][variable_names.index("x")], valuations[state][variable_names.index("y")])
      choices = range(row_groups[state], row_groups[state + 1])
      if len(choices) == 1:
          continue
      # a choice that is not colored is always enabled
      if position in SAME_MOVE:
          builder.color(choices, same_move)
      elif position[0] == COLUMN:
          builder.color(choices, up_then_left)

  # every assignment must leave at least one choice in every state (complete=True would ask for exactly one)
  builder.check_definition(space, complete=False)
  # build() gives PAYNT's standard coloring if every color is a plain (parameter == option) conjunction, and a general coloring otherwise, as here
  coloring = builder.build(space)
  colored_mdp = paynt.colored_mdp.ColoredMdp(mdp, space, coloring)
  return colored_mdp, builder

cmdp, builder = set_colors()
coloring = cmdp.coloring
space = cmdp.parameter_space
# the factory adds a don't-care action to the relevant states, so this MDP has more choices than the input one. This is not needed in general but we use it for this coloring I can explain later if you are interested.
umdp = cmdp.underlying_mdp

n_states = umdp.nr_states
n_parameters = cmdp.parameter_space.num_parameters
options = cmdp.parameter_space.parameter_options
nci = umdp.nondeterministic_choice_indices.copy()
tm = umdp.transition_matrix

log_acc = "\n"

print(f"Run with {n_states} states and {n_parameters} parameters")


def run_start():
    init = get_init()
    print(f"init: {init}, {get_position(init)}")
    target = get_target()
    print(f"target: {target}, {get_position(target)}\n")
    reached = set()
    unreachable = set()
    s = z3.Solver()
    
    H_ = z3.Int("H")
    #s.add(H_ == 4) #toggle to fail reaching 13 (and 12) (in thijs/adapted-dt-maze)
    #s.add(H_ > 1) #toggle to fail reaching 12 (in thijs/adapted-dt-maze)
    

    #bfs_run(reached, init, 1)
    #dfs_run(reached, init, target)
    #print(f"Reached via preprocessing: {reached}")

    # state s is reachable if there is a policy consistent path from init to target trough s
    reachables = [z3.Bool('r_%i' %x) for x in range(n_states)]
    reachability_constraints(s, reachables, init, target)
    
    print(f"\nThe reachability constraints: \n\n {s} \n\n")

    time_internal = time.time()
    for state in range(n_states):
      position = (valuations[state][variable_names.index("x")], valuations[state][variable_names.index("y")])
      s.push()
      print(f"{state} ({position}) in reached: {state in reached}")
      if not ((state in reached) or (state in unreachable)):
        s.add(reachables[state])
        if(s.check() == z3.sat):
            print("SAT")
            m = s.model()
            print(f"{m}\n")
            for x in range(n_states):
                #print(f"{x} : {m.evaluate(reachables[x], model_completion=True)}")
                if m.evaluate(reachables[x], model_completion=True):
                  reached.add(x)
        else:
            print("UN\n")
            unreachable.add(state)
      else:
        print("REACHED\n")
      s.pop()
    print(f"UNREACHABLE: {unreachable}")
    log("time spent in SMT loop: " + str(time.time() - time_internal) + " s\n")

       
def reachability_constraints(s, reachables, init, target):
    action_labels, choice_to_action = payntbind.synthesis.extractActionLabels(mdp)
    parents = create_parents_dict(init)
    s.add(reachables[init])
    s.add(reachables[target])
    
    for state in range(n_states):
      print(f"\nConsidering {state}")

      #initial state does not have parents
      if state == init:
        continue

      print(f"parents of {state}, {get_position(state)}: {parents[state]}")
      parent_constraints = []
      
      for p in parents[state]:

        if coloring.getStateToHoles()[p].empty():
            parent_constraints.append(reachables[p] == reachables[state])
        else:
          print(f"{p} is colored: {coloring.getStateToHoles()[p]}")
          parent_choices = get_parent_choices(state, p)
            
          for parent_choice in parent_choices:
            f = paynt.utils.coloring.choice_formula(coloring, parent_choice, space)
            # If a state is reachable, then at least one of it's parents must be reachable AND the according policy is active (or it has no parents)
            if not z3.is_false(f):
              parent_constraints.append(z3.Implies(reachables[state], z3.And(reachables[p], f)))

      if not parent_constraints:
        print(f"Warning: state {state} is disconnected")
      s.add(z3.Or(parent_constraints))


# Creates a dictionary of state's parents
def create_parents_dict(init):
  parents = {}
  parents.setdefault(init, set())
  for v in range(n_states):
    for choice in range(nci[v], nci[v+1]):
      for edge in tm.get_row(choice):
        # Excludes states to be their own parent (!)
        if not edge.column == v:
          parents.setdefault(edge.column, set()).add(v)
  return parents


# Extracts the choices that lead from a state's parent to state
def get_parent_choices(s, p):
  choices = []
  for choice in range(nci[p], nci[p+1]):
    for edge in tm.get_row(choice):
      if edge.column == s:
        choices.append(choice)
  return choices
    


# Extracts a single (!) intial state
def get_init():
  inits = umdp.initial_states
  if len(inits) != 1:
      print(f"RUNTIME WARNING: multiple initial states")      
  return inits[0]


# Extracts a single (!) target state
def get_target():
  targets = []
  for i in range(n_states):
    if not umdp.get_labels_of_state(i) == set() and not umdp.get_labels_of_state(i) == {'init'}:
      targets.append(i)
  if len(targets) != 1:
    print(f"RUNTIME WARNING: zero or multiple target states")
  return targets[0]

def get_position(state):
   return (valuations[state][variable_names.index("x")], valuations[state][variable_names.index("y")])


def bfs_run(reached, init, depth):
  time_bfs = time.time()
  explored = custom_infeasible.BFS(cmdp, init, depth)
  print(explored)
  for i in range(n_states):
    if explored[i]:
      reached.add(i)
  log("bfs_time (depth " + str(depth) + "): " + str(time.time() - time_bfs) + "s (" + str(sum(explored)) + " states reached)\n")


def dfs_run(reached, init, target):
  time_dfs = time.time()
  pred = custom_infeasible.DFS(cmdp, init, target)
  print([str(i) + ": " + str(x) for i,x in enumerate(pred)])
  c = target
  sum = 0
  while(pred[c] != -1):
    sum += 1
    reached.add(c)
    print(c)
    c = pred[c]
  reached.add(init)
  log("dfs_time: " + str(time.time() - time_dfs) + "s (" + str(sum) + " states reached)\n")


def log(t):
   global log_acc
   log_acc += t

   
def main():
    log("colored MDP: " + str(n_states) + " states, " + str(umdp.nr_choices) + " choices\n")
    log("parameter space: " + str(n_parameters) + " parameters, " + str(cmdp.parameter_space.size) + " possible assignments\n\n")

    time_start_og = time.time()
    run_start()
    log("overall time: " + str((time.time() - time_start_og)) +  "s")

    print(log_acc)
         

if __name__ == "__main__":
    main()
