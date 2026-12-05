# P0/P1精确投影：限定命题T1

定义n=c+t+o、p=t+o、f=o。固定W、完整组件b=(10,6,4)、专用资源S,C,F、组件配额S_i、终端支持、预算B。假设：(H1)整数数量且一套完整组件产出一Pack；(H2)单一20/1/1路径；(H3)准备起点零专用库存，所有作业在[-W,0]内完成；(H4)自由启动、仅总配额，无逐期限制/日历/共享正常占用；(H5)风险前节点无限准备库容；(H6)揭示时所有管道为0且OEM于0可用；(H7)准备成本为n+alpha*p+beta*f，alpha,beta>=0；(H8)后续网络、背景、风险全部相同，风险后只读c,t,o；(H9)供应只能在-W及之后启动，不存在提前释放/其他可绕行路径。

P0集合为非负整数(c,t,o)，满足n<=S，b_i*n<=S_i，p<=C，f<=F，支持约束及n+alpha*p+beta*f<=B；W<20则n=0，W<21则p=0，W<22则f=0。

必要性：逐期平衡求和，终端零在途给sum(u)=n、sum(p_s)=p、sum(f_s)=f；总量和逐组件约束即P0约束。任一单位C至少20期，T至少21期，O至少22期，故时间零化条件必要；成本相同，预算保留。不是从9组数值相等推出。

充分性（逐单位构造，允许同一时期先收后用）：C分支u[-20]=c，于0到达；T分支u[-21]=t，于-1到达，p[-1]=t，于0完成；O分支u[-22]=o，于-2到达，p[-2]=o，于-1完成，f[-1]=o，于0到达/可用。若分支数量>0，P0相应窗口条件保证启动不早于-W。重叠事件按量相加。每一状态非负，所有数量与配额相等，无跨揭示管道；逐组件库存=b_i*C_s。该JIT见证存在，不能人为删除。因此F0=proj_(c,t,o) F1。

成本和追索：P1流成本=n+alpha*p+beta*f，恰为P0成本。给定相同终端，正式direct.build_direct的所有post行、变量、背景和目标同构；同一L1 K_s=floor(a_s*c)，所以Q0(x,omega)=Q1(x,omega)。共享一个PRE块给非预见性；终端服务—费用词典序最优值和最优终端集合相同。时间和追索轨迹不必唯一。

结论：PROVED_UNDER_STATED_ASSUMPTIONS，适用于当前Q总配额、零时间成本的研究域。代码对应src/prefab_b0_parametric/direct.py:build_direct（pre_total/pre_balance/pre_terminal/pre_no_cross/pre_window/pre_budget）；preparation.py:jit_plan,replay,aggregate_feasible；schema.py:Preparation。原9对结果仅是实现验证。不是新的通用网络流投影定理；文献原创性单独待查。
