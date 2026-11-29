import paynt.parser.sketch
import z3
from collections import deque
import sys

crazy = z3.Solver()

def BFS(colored_mdp, s, depth):
  nci = colored_mdp.underlying_mdp.nondeterministic_choice_indices.copy()
  #init
  q = deque()
  explored = [False for i in range(colored_mdp.underlying_mdp.nr_states)]
  path = [-1 for x in range(colored_mdp.parameter_space.num_parameters)]
  q.append((s,path))
  explored[s] = True

  # key = vertex, value = list of paths leading to vertex
  paramex = {} 

  # main loop: consider unexplored vertex-path combinations until queue is empty or all vertices are explored
  while(q):
    #if(all(explored)):
    #  break
    
    v,path = q.popleft()
    print(f"{v}")
    #print(f"---------------\ndequeued vertex: {v}, path: {path[18:]}\n---------------")

    # choice from vertex must be consistent with path\
    for choice in range(nci[v], nci[v+1]):
      consistent, c_path = consistent_choice(colored_mdp, choice, path)
      if (consistent):   
        depth -= 1         
        for edge in colored_mdp.underlying_mdp.transition_matrix.get_row(choice):
            u = edge.column
            if u in paramex:
              # keep the list of paths to vertex u unique under subsetequality
              if not subseteq(tuple(c_path),paramex[u]):
                q.append(((u), c_path))
                paramex[u].append(tuple(c_path))
                explored[u] = True
            else:
              q.append(((u), c_path))
              paramex.update({u : [tuple(c_path)]})
              explored[u] = True
      if depth <= 0:
        break
  return explored

def DFS(cmdp, s, t):
  stack = []
  pred = [-2 for i in range(cmdp.underlying_mdp.nr_states)]
  path = [-1 for x in range(cmdp.parameter_space.num_parameters)]
  stack.append(s)
  pred[s] = -1
  if (DFS_visit(cmdp, stack, path, pred, t)):
    return pred
  else:
    return [-2 for i in range(cmdp.underlying_mdp.nr_states)]
    
def DFS_visit(cmdp, stack, path, pred, target):
  nci = cmdp.underlying_mdp.nondeterministic_choice_indices.copy()
  if(len(stack) == 0):
    # This should in principle never happen
    return False
  c = stack.pop()
  print(f"considering {c}")
  path_save = path.copy()
  for choice in range(nci[c], nci[c+1]):
    path = path_save
    print(f"\nchoice: {choice}")
    consistent, c_path = consistent_choice(cmdp, choice, path)
    if (consistent): 
      for edge in cmdp.underlying_mdp.transition_matrix.get_row(choice):
        print(edge)
        if pred[edge.column] == -2:
          if edge.column == target:
            pred[edge.column] = c
            return True
          stack.append(edge.column)
          pred[edge.column] = c
          if (DFS_visit(cmdp, stack, c_path, pred, target)):
            return True
        #print(f"edge: {edge}")

def consistent_choice(cmdp, choice, path):
  coloring = cmdp.coloring
  space = cmdp.parameter_space 
  domains = paynt.utils.coloring.parameter_space_formula(space)
  formula = paynt.utils.coloring.choice_formula(coloring, choice, space)
  crazy.add(domains, formula)
  if crazy.check() == z3.sat:
    variables = paynt.utils.coloring.parameter_variables(space)
    tree = space.construct_assignment([crazy.model().eval(variable, model_completion=True).as_long() for variable in variables])
    print("one possible assignment of parameters that respects the coloring of the given choice:")
    print(f"a tree making choice {choice}: {tree}")
    print()
  return (True, path)

def subseteq(curr, ls):
  for l in ls:
    ssq = True
    for i in range(len(curr)):
      if l[i] != -1: #skip all uninits
        if l[i] != curr[i]:
          ssq = False
    if ssq:
      return True
  return False

def main():
    if len(sys.argv) != 2:
        print("provide path argument from directory models e.g. thijs/G_Reach")
        sys.exit(1)

    filepath = sys.argv[1]
    print(f"Path: {filepath}")

    SKETCH_PATH = "models/" + filepath + "/sketch.templ"
    PROPERTIES_PATH = "models/" + filepath + "/sketch.props"

    colored_mdp_factory, task = paynt.parser.sketch.Sketch.load_sketch(
    SKETCH_PATH, PROPERTIES_PATH
    )

    colored_mdp = colored_mdp_factory.build()

    print(f"colored MDP: {colored_mdp.underlying_mdp.nr_states} states, {colored_mdp.underlying_mdp.nr_choices} choices\n")
    print(f"parameter space ({colored_mdp.parameter_space.num_parameters} parameters, {colored_mdp.parameter_space.size} possible assignments):")

    #coloring_assignments = colored_mdp.coloring.getChoiceToAssignment()
    #print(f"translated coloring for choice 1: {[colored_mdp.parameter_space.parameter_options_to_string(param, [option]) for param, option in coloring_assignments[1]]}")

    res = BFS(colored_mdp, 0)
    print(res)
    print([str(i) + ": " + str(x) for i,x in enumerate(res)])
    print(f"\n-----------\nConclusion\n-----------\nall vertices reached: {all(res)}")
    print(f"unvisited vertices: {[i for i,r in enumerate(res) if not r]}")

if __name__ == "__main__":
    main()
