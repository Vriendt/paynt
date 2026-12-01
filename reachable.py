import paynt.parser.sketch
import sys
import z3
import infeasible
import time
import random

if len(sys.argv) != 2:
    print("please provide path argument from directory models e.g. thijs/G_Reach")
    sys.exit(1)

filepath = sys.argv[1]
print(f"Path: {filepath}")

SKETCH_PATH = filepath + "/sketch.templ"
PROPERTIES_PATH = filepath + "/sketch.props"

colored_mdp_factory, task = paynt.parser.sketch.Sketch.load_sketch(
SKETCH_PATH, PROPERTIES_PATH
)

cmdp = colored_mdp_factory.build()
umdp = cmdp.underlying_mdp
n_states = umdp.nr_states
n_parameters = cmdp.parameter_space.num_parameters
options = cmdp.parameter_space.parameter_options
assignment = cmdp.coloring.getChoiceToAssignment().copy()
nci = umdp.nondeterministic_choice_indices.copy()
tm = umdp.transition_matrix

log_acc = "\n"
results = filepath.replace('/','_') + "_results.txt"
open(results, "w")

def run_start():
    init = get_init()
    target = get_target()
    reached = set()
    unreachable = set()
    s = z3.Solver()

    #bfs_run(reached, init, 1)
    #dfs_run(reached, init, target)
    print(f"Reached via preprocessing: {reached}")

    # policy must choose some option per parameter 
    policy = [z3.Int('p_%i' %x) for x in range(n_parameters)]
    s.add(z3.And([z3.Or([policy[i] == options(i)[j] for j in range(len(options(i)))]) for i in range(n_parameters)]))

    # state s is reachable if there is a policy consistent path from init to target trough s
    reachables = [z3.Bool('r_%i' %x) for x in range(n_states)]
    reachability_constraints(s, policy, reachables, init, target)
    print(f"\nThe reachability constraints: \n\n {s} \n\n")

    time_internal = time.time()
    for c in range(n_states):
      s.push()
      print(f"{c} in reached: {c in reached}")
      if not ((c in reached) or (c in unreachable)):
        s.add(reachables[c])

        if(s.check() == z3.sat):
            print("SAT\n")
            m = s.model()
            for x in range(n_states):
                if m.evaluate(reachables[x], model_completion=True):
                  reached.add(x)
        else:
            print("UN\n")
            unreachable.add(c)
      else:
        print("REACHED\n")
      s.pop()
    log(f"UNREACHABLE: {unreachable}")
    log(str(len(unreachable)) + " unreachable states found\n")
    log("time spent in SMT loop: " + str(time.time() - time_internal) + " s\n")

       
def reachability_constraints(s, policy, reachables, init, target):
    parents = create_parents_dict(init)
    s.add(reachables[init])

    if target >= 0:
      s.add(reachables[target])
    
    for state in range(n_states):
      print(f"Considering state {state} with parents {parents[state]}")

      #initial state does not need to be reached by (potential) parents
      if not state == init:

          some_parent = z3.Or(
            [
              z3.And(
                reachables[parent],
                z3.Or(
                    [
                      z3.And([policy[param] == value for param, value in assignment[action]]) 
                      for action in get_parent_actions(state, parent)
                    ]
                )
              )
              for parent in parents[state]
            ]
          )

          # If a state is reached, then at least one of it's parents must have reached it via some action
          s.add(z3.Implies(reachables[state], some_parent))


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

# returns the actions that lead from a state's parent to state
def get_parent_actions(s, p):
  actions = []
  for action in range(nci[p], nci[p+1]):
      for edge in tm.get_row(action):
        if edge.column == s:
            actions.append(action)
  return actions

# Extracts a single (!) intial state
def get_init():
  inits = umdp.initial_states
  if len(inits) != 1:
      log("WARNING: multiple initial states\n")      
  return inits[0]

# returns a single (!) target state, or -1 if there is no target
def get_target():
  targets = []
  for i in range(n_states):
    if 'goal' in umdp.get_labels_of_state(i):
      targets.append(i)
  if targets:
    log("Checking policy consistent reachability from init to target ...\n")
    if len(targets) > 1:
      log("WARNING: multiple target states\n")
    return targets[0]
  else: 
     log("No target state! Checking policy consistent reachability from init ...\n")
     return -1


def bfs_run(reached, init, depth):
  time_bfs = time.time()
  explored = infeasible.BFS(cmdp, init, depth)
  print(explored)
  for i in range(n_states):
    if explored[i]:
      reached.add(i)
  log("bfs_time (depth " + str(depth) + "): " + str(time.time() - time_bfs) + "s (" + str(sum(explored)) + " states reached)\n")

def dfs_run(reached, init, target):
  time_dfs = time.time()
  pred = infeasible.DFS(cmdp, init, target)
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
   result = filepath.replace('/','_') + ".txt"
   with open("results/" + result, "a") as f:
      f.write(t)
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


"""

PERSONAL NOTES
- States that can't be reached from init under ANY policy
- States that can't reach the target under ANY policy

Marked: States that are on a policy consistent path from init to target
i.e. states that can be reached from init under policy p and that reach target under policy p
note that the states dashed above can be removed as well, but need SMT computing as well:
remove either
  - s.add(reachables[target])
  - s.add(reachables[init])

"""