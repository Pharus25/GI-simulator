# 待办清单

每完成一项，把 `[ ]` 改成 `[x]` 并在行尾写上完成日期；条目只保留名称、键与日期，不写实现说明（实现见代码与提交记录，与 gcsim 的对照结论写进 [GCSIM.md](GCSIM.md)）。

**“完成”的标准**（按 [EXTENDING.md](EXTENDING.md) 的验收清单）：已在 `extensions/builtins.py` 注册，`validation.py` 不再有 TODO，测试通过，机制文档已重新生成（`scripts/generate_mechanism_docs.py`）；角色还要在自己包的 `timings.json` 补齐帧数据，能用于按帧战斗。

骨架生成：`python scripts/new_extension.py <character|weapon|artifact> <上游键> --register`

## 已完成（截至 2026-12-16）

本地数据（7.2）中的角色、武器、圣遗物已全部注册：除千星奇域的「奇偶」（`manekin` / `manekina`）外的全部角色（旅行者七种元素形态）、256 件武器、63 套圣遗物。原 P0–P18 分批清单（共 467 项）已全部勾完，2026-12-16 精简为本节；完整清单见提交 `db946e9` 中的 TODO.md。

## P6：引擎精度与已知差异（暂缓）

- [x] gcsim 同帧结算顺序（`gcsim_frame_order`）（2026-12-19）
- [x] gcsim 式 `wait`（`gcsim_wait`）（2026-12-19）

## 暂定帧数据（`timings.json` 中标为 `provisional`）

- [ ] gcsim 未实现、整套动作帧借用同类角色的：沃雅妮莎 `vodyanitsa`、薇斯纳 `vesna`、卡齐娜 `kachina`、莉奈娅 `linnea`、洛恩 `lohen`、米提亚 `mitya`、奈芙尔 `nefer`、瓦列里 `valeriy`
- [ ] 双手剑重击（其中重云、菲米尼 gcsim 也未实现）：北斗、重云、迪希雅、迪卢克、优菈、菲米尼、嘉明、卡维、雷泽、早柚、辛焱、多莉、基尼奇、爱诺
- [ ] 下落攻击（高空 / 低空 / 坠地冲击）：约 70 名角色沿用通用帧
- [ ] 夜兰长按战技（gcsim 只有 TODO，按点按帧加长按帧近似）

## 未模拟的角色机制（与战斗伤害相关的）

- [x] 希诺宁四命「荣花之赐」与六命（2026-12-17）
- [x] 那维莱特四命（受治疗生成源水之滴）与六命（延长与额外洪流）（2026-12-17）
- [x] 钟离放置岩脊时与阳华等岩造物的额外共鸣（2026-12-17）

## 远期（需要较大的引擎改动）

- [x] 多目标与范围传播（`extra_enemies`）（2026-12-19）
- [x] 敌人生命值与击败（`Enemy.hp`）（2026-12-19）
- [x] 敌人攻击附着元素（`incoming_element`）（2026-12-19）
