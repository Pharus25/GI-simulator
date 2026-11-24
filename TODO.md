# 新增内容清单

以现有队伍（丝柯克 / 爱可菲 / 芙宁娜 / 沃雅妮莎）为核心挑选，按优先级排列。每完成一项，把 `[ ]` 改成 `[x]`，并在行尾写上完成日期。

**“完成”的标准**（按 [EXTENDING.md](EXTENDING.md) 的验收清单）：已在 `extensions/builtins.py` 注册，`validation.py` 不再有 TODO，测试通过，机制文档已重新生成（`scripts/generate_mechanism_docs.py`）；角色还要补齐 `battle_timings.json` 里的帧数据，能用于按帧战斗。

骨架生成：`python scripts/new_extension.py <character|weapon|artifact> <上游键> --register`

## 已有内容（参考）

- [x] 角色：爱可菲 `escoffier`、丝柯克 `skirk`、芙宁娜 `furina`、沃雅妮莎 `vodyanitsa`
- [x] 武器：香韵奏者 `symphonistofscents`、苍耀 `azurelight`、静水流涌之辉 `splendoroftranquilwaters`、西风剑 `favoniussword`、讨龙英杰谭 `thrillingtalesofdragonslayers`
- [x] 圣遗物：黄金剧团 `goldentroupe`、深廊终曲 `finaleofthedeepgalleries`、千岩牢固 `tenacityofthemillelith`、烬城勇者绘卷 `scrolloftheheroofcindercity`

## P0：冰水 / 冻结队常用队友

### 角色

- [x] 申鹤 `shenhe`（2026-11-19）
- [x] 茜特菈莉 `citlali`（2026-11-19）
- [x] 夜兰 `yelan`（2026-11-19）
- [x] 行秋 `xingqiu`（2026-11-19）
- [x] 枫原万叶 `kaedeharakazuha`（2026-11-19）

### 武器

- [x] 息灾 `calamityqueller`（申鹤，2026-11-19）
- [x] 祭星者之望 `starcallerswatch`（茜特菈莉，2026-11-19）
- [x] 若水 `aquasimulacra`（夜兰，2026-11-19）
- [x] 祭礼剑 `sacrificialsword`（行秋，2026-11-19）
- [x] 苍古自由之誓 `freedomsworn`（万叶，2026-11-19）

### 圣遗物

- [x] 冰风迷途的勇士 `blizzardstrayer`（2026-11-19）
- [x] 昔日宗室之仪 `noblesseoblige`（2026-11-19）
- [x] 翠绿之影 `viridescentvenerer`（2026-11-19）
- [x] 绝缘之旗印 `emblemofseveredfate`（2026-11-20）
- [x] 沉沦之心 `heartofdepth`（2026-11-20）

### 引擎能力

- [x] 按帧战斗自动产生「夜魂迸发」（队伍有纳塔角色时，元素伤害触发，18/12/9 秒冷却）（2026-11-20；`BattleRequest.auto_nightsoul_burst` 可关闭）

## P1：星反应（星扩散 / 星超导，配合沃雅妮莎）

### 角色

- [x] 奥黛塔 `odette`（2026-11-20）
- [x] 桑多涅 `sandrone`（2026-11-20）
- [x] 薇斯纳 `vesna`（2026-11-20）
- [x] 法尔伽 `varka`（2026-11-20）
- [x] 砂糖 `sucrose`（2026-11-20）

### 武器

- [x] 漩流颂歌 `hymnofthemaelstrom`（2026-11-20）
- [x] 蝶变 `beyondthechrysalis`（2026-11-20）
- [x] 超越之匙 `ateaspoonoftranscendence`（2026-11-20）
- [x] 星鹫赤羽 `astralvulturescrimsonplumage`（2026-11-20）
- [x] 寝正月初晴 `sunnymorningsleepin`（2026-11-20）

### 圣遗物

- [x] 血红之证 `scarletproof`（2026-11-20）
- [x] 影中沉凝的幻灭 `disenchantmentindeepshadow`（2026-11-20）
- [x] 天之美赐 `celestialgift`（2026-11-20）
- [x] 昔时之歌 `songofdayspast`（2026-11-20）

## P2：通用武器

- [x] 雾切之回光 `mistsplitterreforged`（2026-11-20）
- [x] 灰河渡手 `fleuvecendreferryman`（2026-11-20）
- [x] 狼牙 `wolffang`（2026-11-20）
- [x] 西风长枪 `favoniuslance`（2026-11-20）
- [x] 西风秘典 `favoniuscodex`（2026-11-20）
- [x] 祭礼残章 `sacrificialfragments`（2026-11-20）
- [x] 流浪乐章 `thewidsith`（2026-11-20）
- [x] 试作金珀 `prototypeamber`（2026-11-20）

## P3：经典队伍（可与 gcsim 对照）

对照队伍：永冻（神里绫华 / 申鹤 / 枫原万叶 / 珊瑚宫心海）、国家队（香菱 / 班尼特 / 行秋 / 砂糖）、丝柯克队（丝柯克 / 爱可菲 / 芙宁娜 / 茜特菈莉，均已实现）。三队角色 gcsim 都有，可用相同配装和手法对比。

### 角色

- [x] 神里绫华 `kamisatoayaka`（2026-11-21）
- [x] 珊瑚宫心海 `sangonomiyakokomi`（2026-11-21）
- [x] 香菱 `xiangling`（2026-11-21）
- [x] 班尼特 `bennett`（2026-11-21）

### 武器

- [x] 不灭月华 `everlastingmoonglow`（心海，2026-11-21）
- [x] 「渔获」 `thecatch`（香菱，2026-11-21）
- [x] 天空之刃 `skywardblade`（班尼特，2026-11-21）

### 圣遗物

- [x] 海染砗磲 `oceanhuedclam`（2026-11-21）
- [x] 炽烈的炎之魔女 `crimsonwitchofflames`（2026-11-21）
- [x] 角斗士的终幕礼 `gladiatorsfinale`（2026-11-21）

### gcsim 对照

- [x] 丝柯克队与 gcsim 对照（相同配装、手法，比较各角色伤害与能量），记录并修复差异（2026-11-21：总伤差 +0.2%）
- [x] 永冻队与 gcsim 对照（2026-11-21：总伤差 +0.35%）
- [x] 国家队与 gcsim 对照（2026-11-21：香菱、班尼特一致；第 596 帧同帧结算顺序不同导致行秋、砂糖的反应链分叉）
- [x] 法尔伽队（法尔伽 / 砂糖 / 班尼特 / 夜兰）与 gcsim 对照（2026-11-21：+0.3%）
- [x] 星烁队（奥黛塔 / 桑多涅 / 万叶 / 茜特菈莉）与 gcsim 对照（2026-11-21：总伤一致）
- [x] 其余四队全员 6 命与 gcsim 对照（2026-11-21：总伤差均在 ±1.1% 内；国家队本身即 6 命）

## P4：月反应队（月感电 / 月绽放，补上雷、草元素）

引擎已支持月感电、月绽放、月结晶，但还没有能开启它们的角色，目前只能靠 `reaction_context` 手动注入。现有角色也没有雷、草元素。下列角色 gcsim 都已实现，可以直接对照。

### 角色

- [x] 伊涅芙 `ineffa`（雷，开启月感电；2026-11-21）
- [x] 菲林斯 `flins`（雷，月感电主 C；2026-11-21）
- [x] 爱诺 `aino`（水，月兆辅助；2026-11-21）
- [x] 菈乌玛 `lauma`（草，开启月绽放；2026-11-21）
- [x] 哥伦比娅 `columbina`（水，月反应通用辅助；2026-11-21）

### 武器

- [x] 支离轮光 `fracturedhalo`（伊涅芙，2026-11-21）
- [x] 血染荒城 `bloodsoakedruins`（菲林斯，2026-11-21）
- [x] 纺夜天镜 `nightweaverslookingglass`（菈乌玛，2026-11-21）
- [x] 帷间夜曲 `nocturnescurtaincall`（哥伦比娅，2026-11-21）

### 圣遗物

- [x] 穹境示现之夜 `nightoftheskysunveiling`（2026-11-21）
- [x] 纺月的夜歌 `silkenmoonsserenade`（2026-11-21）
- [x] 晨星与月的晓歌 `aubadeofmorningstarandmoon`（2026-11-21）

### 引擎能力

- [x] 按队伍中角色自动推导月兆等级、月兆成员和开启的月反应（2026-11-22：读取上游「月兆祝赐」被动，`auto_moonsign` 可关闭）
- [x] 哥伦比娅突破四「新月自己的法则」：月之领域中雷暴云 33% 额外雷击、月绽放产生山月草露（18 秒至多 3 枚）、月笼 33% 额外攻击（2026-11-21：新增 `reaction_extra_hit` 钩子与山月草露）

### gcsim 对照

- [x] 月感电队（菲林斯 / 伊涅芙 / 哥伦比娅 / 砂糖；爱诺缺少已实现的大剑）与 gcsim 对照（2026-11-21：+6.9%，排除 gcsim 支离轮光队序问题后 +2.9%）
- [x] 月绽放队（菈乌玛 / 哥伦比娅 / 行秋 / 砂糖）与 gcsim 对照（−1.7%；2026-11-22）

## P5：雷 / 草经典队（可与 gcsim 对照）

对照队伍：雷国家（雷电将军 / 香菱 / 行秋 / 班尼特，只需新增雷电将军）、绽放（妮露 / 纳西妲 / 心海 / 白术）、超绽放（纳西妲 / 久岐忍 / 行秋 / 夜兰）。

### 角色

- [x] 雷电将军 `raidenshogun`（2026-11-21）
- [x] 纳西妲 `nahida`（2026-11-21）
- [x] 妮露 `nilou`（2026-11-21）
- [x] 白术 `baizhu`（2026-11-21）
- [x] 久岐忍 `kukishinobu`（2026-11-21）

### 武器

- [x] 薙草之稻光 `engulfinglightning`（雷电将军）
- [x] 千夜浮梦 `athousandfloatingdreams`（纳西妲）
- [x] 圣显之钥 `keyofkhajnisut`（妮露）
- [x] 铁蜂刺 `ironsting`（久岐忍）

### 圣遗物

- [x] 深林的记忆 `deepwoodmemories`
- [x] 乐园遗落之花 `flowerofparadiselost`
- [x] 饰金之梦 `gildeddreams`
- [x] 花海甘露之光 `vourukashasglow`

### 引擎能力

- [x] 元素共鸣补齐强能之雷（反应产球）和蔓生之草（反应后额外精通）

### gcsim 对照

- [x] 雷国家与 gcsim 对照
- [x] 绽放队与 gcsim 对照
- [x] 超绽放队与 gcsim 对照

## P6：引擎精度与已知差异（暂缓）

P4、P5、P7 已完成（2026-11-24 评估）：多数队伍对照的剩余差异来自同帧结算顺序，建议先做这一组。

### 同帧结算顺序（对齐 gcsim）

本项目：单个事件堆，按 `(帧, priority, 入队序号)` 排序（到期 0 → 默认 1 → 持续期结束 2）。gcsim 每帧依次：道具碰撞 → 敌人任务队列与附着衰减 → 道具 tick（如草原核）→ 岩造物 → 护盾 / 草露 → 各角色任务队列（按队伍顺序，`QueueCharTask`）→ 核心任务队列（按执行帧与入队 id，`Tasks.Add` 与延迟大于 0 的 `QueueAttack`）→ 能量 / 受击 → 新动作；增益在到期帧即失效。

- [ ] 事件分层：引入与 gcsim 相同的阶段（敌人 / 道具 → 角色队列 → 核心任务 → 动作），同层按入队先后
- [ ] 各角色计时改用与 gcsim 相同的队列与入队时机：角色队列还是核心任务、施放时一次性入队还是逐跳链式入队、任务里再入队 1 帧延迟攻击的中转（如行秋雨帘剑）、带快照延迟的攻击
- [ ] 国家队第 596 帧：砂糖爆发跳伤应先于行秋雨帘剑结算（gcsim 此时无附着、不扩散；本项目砂糖多 2 段、+35%，行秋 +10%）
- [ ] 月绽放队第 298 帧：哥伦比娅引力涟漪首跳在角色队列中，应先于爆发命中结算（gcsim 多一次月绽放、多一个草原核）
- [ ] 钟离长按岩脊初始伤害：本项目同帧先吃到护盾减抗与千岩牢固，gcsim 先命中（胡桃队、希诺宁双岩队钟离 +4.7%）
- [ ] 分层后逐一复核可能同源的差异：胡桃重击多蒸发一次；玛薇卡队冰附着与融化先后（班尼特 −6.4%、茜特菈莉 +1.2% / +5%）；那维莱特、芙宁娜生命值变化先后；双雷队一次感电的归属；绽放队妮露有一个核心早于金杯生效；超绽放队 gcsim 出现蔓激化而本项目没有
- [ ] 对齐后重跑 `examples/gcsim/` 全部对照，更新 BATTLE.md 的结果表

### 其余精度项

- [ ] 可选「施放时锁定属性」模式，与 gcsim 入队时锁面板一致，用于对照
- [ ] 可选 gcsim 式 `wait` 语义（从上一动作最早可取消帧开始计时）
- [ ] 沃雅妮莎产球数据（当前暂定 0），以及仍标为暂定的动画 / 命中帧，从 gcsim 或 KQM 查实后替换
- [ ] 班尼特二段蓄力与四命追击
- [ ] 角色自身附着与领域附着（如班尼特领域的火元素附着）
- [ ] 草原核生成延迟 30 帧、超绽放伤害延迟 60 帧（gcsim `dendrocore.Delay` 与超绽放任务），超绽放队对照 +5.4% 的主要来源；gcsim 的核心生成后 300 帧爆炸（反应后共 330 帧），本项目为反应后 360 帧，需查实后统一

## P7：复用现有角色的热门队（可与 gcsim 对照）

每队只需新增一两名角色，其余队友已实现。gcsim 都已实现。

对照队伍：纳塔火队（玛薇卡 / 希诺宁 / 茜特菈莉 / 班尼特）、胡桃双水（胡桃 / 夜兰 / 行秋 / 钟离）、那维莱特队（那维莱特 / 芙宁娜 / 万叶 / 希诺宁）、甘雨永冻（甘雨 / 申鹤 / 万叶 / 心海）。

### 角色

- [x] 玛薇卡 `mavuika`（火，战意与夜魂；可检验自动夜魂迸发）
- [x] 希诺宁 `xilonen`（岩，减抗通用辅助，纳塔）
- [x] 胡桃 `hutao`（火，需要角色自身扣血）
- [x] 钟离 `zhongli`（岩，只做减抗与伤害；护盾吸收不模拟）
- [x] 那维莱特 `neuvillette`（水，重击扣血，与芙宁娜的血量变化联动）
- [x] 甘雨 `ganyu`（冰）

### 武器

- [x] 焚曜千阳 `athousandblazingsuns`（玛薇卡）
- [x] 岩峰巡歌 `peakpatrolsong`（希诺宁）
- [x] 护摩之杖 `staffofhoma`（胡桃）
- [x] 万世流涌大典 `tomeoftheeternalflow`（那维莱特）
- [x] 阿莫斯之弓 `amosbow`（甘雨）

### 圣遗物

- [x] 黑曜秘典 `obsidiancodex`
- [x] 逐影猎人 `marechausseehunter`

### 引擎能力

- [x] 角色自身扣血（胡桃战技、那维莱特重击），沿用芙宁娜已有的血量变化记录

### gcsim 对照

- [x] 纳塔火队与 gcsim 对照
- [x] 胡桃双水与 gcsim 对照
- [x] 那维莱特队与 gcsim 对照
- [x] 甘雨永冻与 gcsim 对照

## 远期（需要较大的引擎改动）

- [ ] 多目标与范围传播（多个敌人、扩散传播到其他目标）
- [ ] 护盾系统（护盾强效、吸收量；可接入钟离、坚定之岩的护盾下增伤与减抗、结晶护盾）
- [ ] 奈芙尔 `nefer`（月绽放主 C；gcsim 未实现，需按本地数据自行核对）
