# python generate.py [N] [K] > sketch.templ: N nodes, configuration values 1..K
import sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 5
K = int(sys.argv[2]) if len(sys.argv) > 2 else 4

print(f"""// N = {N} nodes are updated to a configuration value V (the hole), each in its own time. Every node stores the value it installed,
// so the quotient lets the nodes install different values: (K+1)^N states, while a member reaches 2^N and all members together K*2^N - K + 1.
dtmc

hole int V in {{1..{K}}};

// a higher value installs faster
formula p = V / (V_MAX + 1);

module node1
    c1 : [0..V_MAX] init 0;
    [step] c1 = 0 -> p : (c1'=V) + 1-p : true;
    [step] c1 > 0 -> true;
endmodule
""")
for i in range(2, N + 1):
    print(f"module node{i} = node1 [c1=c{i}] endmodule")
print(f"""
label "done" = {" & ".join(f"c{i} > 0" for i in range(1, N + 1))};

rewards "steps"
    [step] true : 1;
endrewards""")
