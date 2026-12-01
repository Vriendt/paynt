# python generate.py [Q] [C] [B] [J] > sketch.templ: Q queues, C job classes, at most B jobs of a class per queue, J jobs in total
import sys

Q = int(sys.argv[1]) if len(sys.argv) > 1 else 2
C = int(sys.argv[2]) if len(sys.argv) > 2 else 3
B = int(sys.argv[3]) if len(sys.argv) > 3 else 2
J = int(sys.argv[4]) if len(sys.argv) > 4 else 6

print(f"""// J = {J} jobs of C = {C} classes arrive one at a time and are routed by a routing table: class c goes to queue R{{c}} (the holes) of Q = {Q}
// queues. Each queue counts its jobs per class and serves the lowest class first. In every member, all jobs of a class sit in one queue; the
// quotient picks the hole value anew for every arrival, so the jobs of a class can spread over all queues.
dtmc

const double SERVE = 0.6;
""")
for c in range(1, C + 1):
    print(f"hole int R{c} in {{1..{Q}}};")
print(f"""
module arrivals
    ph : [0..2] init 0;
    cls : [0..{C}] init 0;
    a : [0..{J}] init 0;
    [draw] ph = 0 & a < {J} -> {" + ".join(f"1/{C} : (cls'={c}) & (a'=a+1) & (ph'=1)" for c in range(1, C + 1))};
    [draw] ph = 0 & a = {J} -> (cls'=0) & (ph'=1);
    [route] ph = 1 -> (ph'=2);
    [serve] ph = 2 -> (ph'=0);
endmodule
""")
for q in range(1, Q + 1):
    print(f"module queue{q}")
    for c in range(1, C + 1):
        print(f"    n{q}_{c} : [0..{B}] init 0;")
    print("    [route] cls = 0 -> true;")
    for c in range(1, C + 1):
        print(f"    [route] cls = {c} -> (n{q}_{c}'=(R{c} = {q} ? min({B},n{q}_{c}+1) : n{q}_{c}));")
    for c in range(1, C + 1):
        before = "".join(f"n{q}_{d} = 0 & " for d in range(1, c))
        print(f"    [serve] {before}n{q}_{c} > 0 -> SERVE : (n{q}_{c}'=n{q}_{c}-1) + 1-SERVE : true;")
    print(f"    [serve] {' & '.join(f'n{q}_{c} = 0' for c in range(1, C + 1))} -> true;")
    print("endmodule\n")
total = " + ".join(f"n{q}_{c}" for q in range(1, Q + 1) for c in range(1, C + 1))
print(f"""label "done" = a = {J} & ph = 0 & {total} = 0;

rewards "waiting"
    [serve] true : {total};
endrewards""")
