# python generate.py [N] [S] [T] > sketch.templ: N replicas, memory values 0..S-1, accept after T ones
import sys

N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
S = int(sys.argv[2]) if len(sys.argv) > 2 else 3
T = int(sys.argv[3]) if len(sys.argv) > 3 else 2

print(f"""// N = {N} replicas of one finite-state controller read the same random input bits. The controller has memory values 0..{S - 1}, the holes
// M_m_e give the next memory after reading bit e in memory m, and memory {S - 1} means "accept". The run stops when a majority accepts, which
// should happen once {T} ones have been read, not earlier. A scheduler runs the replicas one after another on each bit, and a replica may
// crash (it stops, its memory cleared). In every member all running replicas hold the same memory; the quotient picks the hole value anew
// for each replica, so running replicas can disagree.
dtmc

const double ONE = 0.5;
const double CRASH = 0.05;
""")
for m in range(S):
    for e in range(2):
        print(f"hole int M_{m}_{e} in {{0..{S - 1}}};")
print(f"""
module input
    ph : [0..{N}] init 0;
    e : [0..1] init 0;
    ones : [0..{T}] init 0;
    [read] ph = 0 & !accept -> ONE : (e'=1) & (ones'=min({T},ones+1)) & (ph'=1) + 1-ONE : (e'=0) & (ph'=1);
    [stop] ph = 0 & accept -> true;""")
for i in range(1, N + 1):
    print(f"    [run{i}] ph = {i} -> (ph'={(i + 1) % (N + 1)});")
print("""endmodule

module replica1
    m1 : [0..""" + str(S - 1) + """] init 0;
    up1 : bool init true;""")
for m in range(S):
    for e in range(2):
        print(f"    [run1] up1 & m1 = {m} & e = {e} -> 1-CRASH : (m1'=M_{m}_{e}) + CRASH : (up1'=false) & (m1'=0);")
print("""    [run1] !up1 -> true;
endmodule
""")
for i in range(2, N + 1):
    print(f"module replica{i} = replica1 [m1=m{i}, up1=up{i}, run1=run{i}] endmodule")
votes = " + ".join(f"(up{i} & m{i} = {S - 1} ? 1 : 0)" for i in range(1, N + 1))
print(f"""
formula votes = {votes};
formula accept = votes > {N // 2};
label "good" = ph = 0 & accept & ones = {T};""")
