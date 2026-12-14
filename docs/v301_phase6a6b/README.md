# Phase 6A-6B | 汽车机制实验经济输入独立复核

**CONDITIONAL PASS**。只开放显式选用的汽车输入构造及精确分数回放。企业预测、未支持的付款方式和正式求解仍关闭。技术基线 PR #38，数值证据 PR #39。没有重新求解或替换技术答案。

## 证据与勘误

sources.json 保留三份外部附件原字节 SHA-256 及工作簿26个引用地址。review.py 逐项比较 Excel 七表关键字段、公式缓存、JSON、说明中的总价及参考额和 #38 物理路径。外部正文重点回查 S1、S2、S4、S5、S8，未把其余链接的一致性当成全文核验。17 个原企业字段键均一致，仍为 NULL。

- [Argonne LFP p.25](https://www.anl.gov/sites/www/files/2026-09/GPRA2026%202026-08-19.pdf#page=25) 与 [NMC p.12](https://www.anl.gov/sites/www/files/2026-09/GPRA%202026.pdf#page=12) 是 BatPaC 成本模型算例，非企业边际发票。NMC 5581+1016+2006+449=9052，工作簿成本 D14 为0，附件正文及证据表“差1”不成立。原表112美元对应总价1.2373%，与印列0.5%不符。使用金额而非印列比例，另按购入套件价值作分母。装配属于制造子项。
- [DAT合同价](https://www.dat.com/company/news-events/news-releases/dat-spot-truckload-rates-surged-in-december-despite-small-gains-in-freight-volume) 支持每英里2.46美元，[历史里程](https://www.dat.com/blog/dry-van-report-length-of-haul-increases-for-truckload-carriers) 支持439英里量级。两段等距、30套及24包、零附加费、三类组件等价分摊均为假设。20日不代表公路行车时间。未调整价格年份，不作同美元实证比较。
- [FRED](https://fred.stlouisfed.org/series/RIFSPBLPNA) 2025年7.37%是资金代理，不直接代表仓储总费率。保持10%主对照。20%、30%作压力档。首段预付仅复算购买本金×20×7.37%/365，51包 LFP 52.483088、NMC 52.306937。未写入预算、持有或在制费。默认到货付且买方直接管道费为零，PRE 仍按启动承诺计费，并未构建现金流模型。预付、预留费和真实合同仍需补证。附件15%容量提议和其他中断假设不启用。

## 选择与隔离

原 inputs 不动。另用 prefab_auto_economics.prices.automotive(data,name,scope,annual,budget) 生成新 Input，后两项传 Fraction。data 必须来自未改价 A-BAL42-V2，拒绝技术例和重复接入。新身份含工序、费率、预算和单价。仅改电池八条 PRE 活动及八个状态的持有单价，不改变正常物料流、资源、风险、POST、授权。历史 #38 的 T1 料按1、T1和OEM包都按1.25计持有；historical/bridge 同活动费改按到位累计价值计，专门用于分离计价边界效应。

设 M 为装配或装配加集成，V=P−M。采购每件1/20，首运每件35.998/(20V)，加工每包M/V，末运每包44.9975/V。逐地点按上述累计投入乘年率/365计日末持有，禁止把总价值再加到流量支出。选择 integrated 是独立推导扩展，同步更新两段运费分母，不代表真实 T1 负责集成。

|情景|V 美元代理|51包参考额|37.6125下同路径包数|75.225下同路径包数|
|---|---:|---:|---:|---:|
|原历史|未校准|75.225|25|51|
|LFP75 assembly|7068|52.277132|36|51|
|NMC94 assembly|8940|52.100981|36|51|
|LFP75 integrated|6628|55.747551|34|51|
|NMC94 integrated|8491|54.856056|34|51|

paths.csv 为四组×32条既有路径精确重估。固定预算0、37.6125、75.225；相对预算0、half、full 按同一额度的参考量先定，不随策略与风险变化。路径包数=min(物理见证数量,预算整除单位费)，不是全域最优。仅凭高档51包相同不能推断经济参数无影响。相对预算和固定预算须分别比较。

## 验证与限制

独立复算从单套美元运费反推，主程序从整车英里费率出发。所有128条历史JIT路径通过精确分数 PRE 回放。五组含桥接组验证刚好可行、少一个费用刻度拒绝、多留一日 T1 持有及身份隔离。原三组34项加6项共40通过。首次检查发现7.37%下四组固定正预算整数化不安全；保留原保护并将其列为明确拒绝测试。四组刻度分别为257982000000000、326310000000000、241922000000000、309921500000000（表顺序），对应预算须严格小于约34.914、27.603、37.232、29.063。故上述两档正固定预算和51包全额在该率下 BLOCK。其他组合逐项检查，不能通过改价格位数解决。10%主档虽通过单系数安全检查，仍需独立审查累计项精度和数值条件，未认证真实 MILP 求解。

复核时设 PYTHONPATH=src，python -B -m prefab_auto_economics.review 外部附件目录；python -B -m pytest tests/test_auto_economics.py tests/test_v301_phase6a2.py tests/test_v301_phase6b0.py tests/test_v301_phase6b1.py -q -p no:cacheprovider。技术结果只读回放 python -B -m prefab_v301_v2.technical_review。
