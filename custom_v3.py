import itertools
import json
import sys
import time
import z3

import paynt.parser.sketch
import custom_v1

if len(sys.argv) != 2:
    print("please provide path argument from directory models_unreachable e.g. aliased-room")
    sys.exit(1)

filepath = sys.argv[1]
print(f"Path: {filepath}")

MODEL_PATH = "models/models_unreachable/" + filepath + "/sketch.templ"
PROPS_PATH = "models/models_unreachable/" + filepath + "/sketch.props"

t0 = time.time()
factory, task = paynt.parser.sketch.Sketch.load_sketch(MODEL_PATH, PROPS_PATH)
colored_mdp = factory.build()
mdp, space, coloring = colored_mdp.underlying_mdp, colored_mdp.parameter_space, colored_mdp.coloring
n, nci, init = mdp.nr_states, list(mdp.nondeterministic_choice_indices), mdp.initial_states[0]
succ = [[e.column for e in mdp.transition_matrix.get_row(c) if e.value != 0] for c in range(mdp.nr_choices)]
build_time = time.time() - t0

variable_names, valuations = paynt.dt._utils.get_state_valuations(mdp)
tm = mdp.transition_matrix

log_acc = ""

def count_reachable():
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
          for c in range(nci[s], nci[s + 1]):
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

def run_start():
    init = get_init()
    print(f"init: {init}, {get_position(init)}")
    target = get_target()
    print(f"target: {target}, {get_position(target)}\n")
    reached = set()
    unreachable = set()
    s = z3.Solver()

    #bfs_run(reached, init, 1)
    #dfs_run(reached, init, target)
    #print(f"Reached via preprocessing: {reached}")

    # state s is reachable if there is a policy consistent path from init to target trough s
    reachables = [z3.Bool('r_%i' %x) for x in range(n)]
    reachability_constraints(s, reachables, init, target)
    
    print(f"\nThe reachability constraints: \n\n {s} \n\n")

    time_internal = time.time()
    for state in range(n):
      position = (valuations[state][variable_names.index("x")], valuations[state][variable_names.index("y")])
      s.push()
      print(f"{state} ({position}) in reached: {state in reached}")
      if not ((state in reached) or (state in unreachable)):
        s.add(reachables[state])
        if(s.check() == z3.sat):
            print("SAT")
            m = s.model()
            print(f"{m}\n")
            for x in range(n):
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
    parents = create_parents_dict(init)
    s.add(reachables[init])
    s.add(reachables[target])
    
    for state in range(n):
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
            print(f"TYPE: {type(coloring)}")
            cta = coloring.getChoiceToAssignment()
            determined_params = []
            for param, option in cta[parent_choice]:
               print(param)
               print(option)
               determined_params.append(z3."param" + str(param) == option)
            print(z3.And(determined_params))
            #f = paynt.utils.coloring.choice_formula(coloring, parent_choice, space)


            # If a state is reachable, then at least one of it's parents must be reachable AND the according policy is active (or it has no parents)
            #if not z3.is_false(f):
              #parent_constraints.append(z3.Implies(reachables[state], z3.And(reachables[p], f)))

      if not parent_constraints:
        print(f"Warning: state {state} is disconnected")
      s.add(z3.Or(parent_constraints))


# Creates a dictionary of state's parents
def create_parents_dict(init):
  parents = {}
  parents.setdefault(init, set())
  for v in range(n):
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
  inits = mdp.initial_states
  if len(inits) != 1:
      print(f"RUNTIME WARNING: multiple initial states")      
  return inits[0]


# Extracts a single (!) target state
def get_target():
  targets = []
  for i in range(n):
    if not mdp.get_labels_of_state(i) == set() and not mdp.get_labels_of_state(i) == {'init'}:
      targets.append(i)
  if len(targets) != 1:
    print(f"RUNTIME WARNING: zero or multiple target states")
  return targets[0]

def get_position(state):
   return (valuations[state][variable_names.index("x")], valuations[state][variable_names.index("y")])


def bfs_run(reached, init, depth):
  time_bfs = time.time()
  explored = custom_v1.BFS(colored_mdp, init, depth)
  print(explored)
  for i in range(n):
    if explored[i]:
      reached.add(i)
  log("bfs_time (depth " + str(depth) + "): " + str(time.time() - time_bfs) + "s (" + str(sum(explored)) + " states reached)\n")


def dfs_run(reached, init, target):
  time_dfs = time.time()
  pred = custom_v1.DFS(colored_mdp, init, target)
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
    log("colored MDP: " + str(n) + " states, " + str(mdp.nr_choices) + " choices\n")
    log("parameter space: " + str(colored_mdp.parameter_space.num_parameters) + " parameters, " + str(colored_mdp.parameter_space.size) + " possible assignments\n\n")

    time_start_og = time.time()
    run_start()
    log("overall time: " + str((time.time() - time_start_og)) +  "s")

    print(log_acc)
         

if __name__ == "__main__":
    main()
