# 原汽车BOM共享结构
本轮直接复读原XLSB的products/BOM/demands，并按订单ID识别VIN，而不靠编号前缀。源SHA=1ea0bcdea3225d308be913c9ca0f377585e1863847c78d6e8eec10b6de82889e。非VIN物料49，单位订单28000。逐物料原始BOM行号、直接VIN父件、非VIN父总成、下游订单覆盖在evidence/automotive_sharing.csv。
A类跨最终配置共享物料数=42；同一底层物料用于多个不同非VIN母总成的B类数=0。原始自身约定保留原件、不当制造环。B类判定针对实际记录，不能把总成被多个VIN采用说成底层料可加工多种专用总成。生产可行性还要operations/弧资格；BOM关系本身不证明逆向拆解。原案例未观察到的B类关系仅在独立设计实例中研究。
```mermaid
graph LR
  dedicated[原始专用底层组件] --> assembly[其实际非VIN母总成]
  assembly --> vinA[采用该总成的VIN配置A]
  assembly --> vinB[采用该总成的VIN配置B]
```
图是共享类型示意，具体ID由证据表给出；没有添加真实替代路径。独立机制图则为G→A_U/B_U→A_D/B_D，再与K齐套装车，明确不是改写原企业BOM。
