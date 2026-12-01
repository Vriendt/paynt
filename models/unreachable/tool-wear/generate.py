# python generate.py [K] [J] [W] [JOBS] > sketch.templ: K tools, J job types, a tool breaks at wear W, JOBS jobs to finish
import sys

K = int(sys.argv[1]) if len(sys.argv) > 1 else 5
J = int(sys.argv[2]) if len(sys.argv) > 2 else 2
W = int(sys.argv[3]) if len(sys.argv) > 3 else 3
JOBS = int(sys.argv[4]) if len(sys.argv) > 4 else 8

print(f"""// A machine finishes JOBS = {JOBS} jobs of J = {J} random types with K = {K} tools: a job of type j uses tool T{{j}} (the holes), and every use may
// wear the tool; a tool with wear {W} breaks the machine. Every member uses at most J tools, so at most J tools ever wear; the quotient picks
// the hole value anew for every job, so any combination of the K tools can wear.
dtmc

const double WEAR = 0.5;
""")
for j in range(1, J + 1):
    print(f"hole int T{j} in {{1..{K}}};")
print(f"""
formula broken = {" | ".join(f"w{k} = {W}" for k in range(1, K + 1))};

module machine
    ph : [0..1] init 0;
    job : [1..{J}] init 1;
    done : [0..{JOBS}] init 0;""")
for k in range(1, K + 1):
    print(f"    w{k} : [0..{W}] init 0;")
draw = " + ".join(f"1/{J} : (job'={j}) & (ph'=1)" for j in range(1, J + 1))
print(f"    [] ph = 0 & done < {JOBS} & !broken -> {draw};")
for j in range(1, J + 1):
    worn = " & ".join(f"(w{k}'=(T{j} = {k} ? min({W},w{k}+1) : w{k}))" for k in range(1, K + 1))
    print(f"    [] ph = 1 & job = {j} -> WEAR : {worn} & (done'=done+1) & (ph'=0) + 1-WEAR : (done'=done+1) & (ph'=0);")
print(f"""    [] ph = 0 & (done = {JOBS} | broken) -> true;
endmodule

label "finished" = done = {JOBS} & !broken;""")
