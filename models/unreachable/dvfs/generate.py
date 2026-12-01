# python generate.py [N] [L] [K] > sketch.templ: N servers, load levels 0..L-1, frequencies 0..K-1
import sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 4
L = int(sys.argv[2]) if len(sys.argv) > 2 else 3
K = int(sys.argv[3]) if len(sys.argv) > 3 else 3

print(f"""// N = {N} identical servers share one frequency policy: a server with load l runs at frequency F{{l}} (the holes). In a round the servers set
// their frequencies one after another, then every load changes at random, faster down at a higher frequency. Each server stores its frequency,
// so in every member two servers that decided with the same load in this round run at the same frequency. The quotient picks the hole value
// anew in every state, so the servers deciding one after another can disagree.
dtmc

const double ARRIVE = 0.3;
""")
for l in range(L):
    print(f"hole int F{l} in {{0..{K - 1}}};")
print(f"""
module rounds
    ph : [0..{N}] init 1;""")
for i in range(1, N + 1):
    print(f"    [decide{i}] ph = {i} -> (ph'={(i + 1) % (N + 1)});")
print(f"""    [work] ph = 0 -> (ph'=1);
endmodule

module server1
    l1 : [0..{L - 1}] init {L - 1};
    f1 : [0..{K - 1}] init 0;""")
for l in range(L):
    print(f"    [decide1] l1 = {l} -> (f1'=F{l});")
drop = f"0.2+0.6*f1/{max(K - 1, 1)}"
print(f"""    [work] true -> ARRIVE*(1-({drop})) : (l1'=min({L - 1},l1+1)) + (1-ARRIVE)*({drop}) : (l1'=max(0,l1-1))
        + 1-ARRIVE*(1-({drop}))-(1-ARRIVE)*({drop}) : true;
endmodule
""")
for i in range(2, N + 1):
    print(f"module server{i} = server1 [l1=l{i}, f1=f{i}, decide1=decide{i}] endmodule")
print(f"""
label "idle" = ph = 1 & {" & ".join(f"l{i} = 0" for i in range(1, N + 1))};

rewards "energy"
    [work] true : {" + ".join(f"(1+f{i})*(1+f{i})" for i in range(1, N + 1))};
endrewards""")
