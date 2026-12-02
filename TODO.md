# 新增内容清单

以现有队伍（丝柯克 / 爱可菲 / 芙宁娜 / 沃雅妮莎）为核心挑选，按优先级排列。每完成一项，把 `[ ]` 改成 `[x]`，并在行尾写上完成日期。

**“完成”的标准**（按 [EXTENDING.md](EXTENDING.md) 的验收清单）：已在 `extensions/builtins.py` 注册，`validation.py` 不再有 TODO，测试通过，机制文档已重新生成（`scripts/generate_mechanism_docs.py`）；角色还要补齐 `battle_timings.json` 里的帧数据，能用于按帧战斗。

P0–P11 以现有队伍为核心挑选；P12 起是截至 7.2 版本的其余角色、武器和圣遗物（P10、P11 与远期里已列出的不再重复）。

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

- [ ] 可选 gcsim 同帧结算顺序模式（敌人 / 道具 → 各角色任务队列 → 核心任务队列 → 新动作，同队列按入队先后），只用于对照，不改变默认结果；含 gcsim 的「未反应命中在帧末才附着元素」（见 BATTLE.md 已知差异）
- [ ] gcsim 同帧内反应立即结算、未反应的附着（空附着或同元素补充）延到帧末：引擎目前立即附着，同帧先附着的元素会被后一段反应掉（万叶流风秋野已在角色内按此排定两段先后）
- [x] 快照帧改为时间轴数据（2026-12-02）：`ActionTiming.snapshot_frame` / `hit_snapshot_frames`（逐段），引擎在该帧冻结施放者面板（敌方减抗减防、命中级加成与 `snapshot: live` 机制仍实时读取），不早于命中帧的段按命中时读取，与本动作同帧命中时排在命中之后（gcsim 在首段命中的任务里入队后续段，如菲林斯爆发）；追加攻击的该字段自触发时刻起算（纳西妲灭净三业、白术灵气脉）；适配器平移命中帧时用 `shift_snapshot`。按 gcsim 作为默认行为，无开关。
  - 改为数据：八重神子（普攻、重击）、莱欧斯利（重击、爆发）、可莉（普攻出手、战技）、基尼奇（炮击）、雅珂达（猫球）、温迪（战技、瞄准射击）、莫娜（战技）、娜维娅（战技、炮击、第三段）、琴（战技、爆发）、迪卢克（爆发）；改后 55 个 gcsim 对照队伍总伤逐一不变
  - 按 gcsim 新增（扫描 gcsim 全部 `QueueAttack` 快照延迟与命中延迟不同、及 `QueueAttackWithSnap` 的调用）：弓箭 / 法器弹体出手时锁定（恰斯卡、茜特菈莉、菲谢尔、甘雨、雅珂达、心海、欧洛伦、达达利亚远程、温迪普攻、夜兰），艾尔海森（爆发第 67 帧、光幕 20/22/26 帧）、阿罗夏重击、神里绫华战技、白术战技与灵气脉、恰斯卡流焰追影弹、夏沃蕾爆发第 43 帧、哥伦比娅月绽放引力干涉、爱可菲冻霜芭菲、菲谢尔召唤、菲林斯爆发与雷霆交响、甘雨冰莲与二段蓄力、胡桃重击与爆发、雅珂达爆发与瓶子、万叶 / 砂糖 / 纳西妲战技、久岐忍爆发、欧洛伦战技、珊德罗涅战技、行秋剑雨、夜兰玄掷玲珑、钟离长按伤害；伊露加、申鹤、妮露丰穰之核、恰斯卡追影弹在 gcsim 中快照即命中，无需处理
  - 仍由适配器手写（需改动或复制快照）：可莉重击（消耗爆裂火花）、莱欧斯利第五段冰锥（复制第五段面板）、七七寒病鬼差、温迪 / 可莉爆发后台波次、可莉一命、基尼奇六命（沿用炮击面板，改用 `execution.frozen()`）
  - 未处理（差距仅数帧或无对应时序条目）：纳西妲六命（1 帧）、白术二命（13 帧）、爱诺、珊德罗涅重击、布伦妮四命（复用誓锤快照）
  - 与 gcsim 对照（13 个总伤变化的队伍，300 次迭代）：国家队 +2.30% → −0.55%（行秋 +11.6% → +1.9%）、温迪超载 +1.42% → −0.14%（菲谢尔 +4.4% → −0.2%）、夏沃蕾超载夏沃蕾 +4.7% → 0.00%、恰斯卡队单种子恰斯卡 +2.5% → +2.0%（追影弹元素随机，种子平均未重测）、丝柯克队 +0.19% → +0.11%、月绽放 −1.65% → −1.45%；夜兰玄掷玲珑、白术战技、甘雨冰莲与霜华矢、菲林斯爆发逐段数值改为与 gcsim 一致，相应队伍总伤的小幅移动（阿蕾奇诺队 −1.48% → −1.13%、绽放队 −0.53% → −0.58%、克洛琳德队 −0.05% → −0.07%、甘雨队单种子 −2.48% → −2.55%）来自蒸发次数、灵气脉时刻与冰棱落点等既有差异
- [ ] 可选 gcsim 式 `wait` 语义（从上一动作最早可取消帧开始计时）
- [ ] 沃雅妮莎产球数据（当前暂定 0），以及仍标为暂定的动画 / 命中帧，从 gcsim 或 KQM 查实后替换
- [x] 班尼特二段蓄力与四命追击（2026-11-24）
- [x] 草原核生成延迟 30 帧、超绽放伤害延迟 60 帧、烈绽放与爆炸延迟 1 帧、生成后 300 帧到期，按 gcsim 统一（2026-11-24）

## P7：复用现有角色的热门队（可与 gcsim 对照）

每队只需新增一两名角色，其余队友已实现。gcsim 都已实现。

对照队伍：纳塔火队（玛薇卡 / 希诺宁 / 茜特菈莉 / 班尼特）、胡桃双水（胡桃 / 夜兰 / 行秋 / 钟离）、那维莱特队（那维莱特 / 芙宁娜 / 万叶 / 希诺宁）、甘雨永冻（甘雨 / 申鹤 / 万叶 / 心海）。

### 角色

- [x] 玛薇卡 `mavuika`（火，战意与夜魂；可检验自动夜魂迸发）
- [x] 希诺宁 `xilonen`（岩，减抗通用辅助，纳塔）
- [x] 胡桃 `hutao`（火，需要角色自身扣血）
- [x] 钟离 `zhongli`（岩，只做减抗与伤害；2026-11-28 接入护盾系统：受击吸收、坚璧、六命治疗、击破后减抗结束）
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

## P8：复用现有角色的热门队（第二批，可与 gcsim 对照）

每队只需新增一两名角色，其余队友已实现。gcsim 都已实现。

对照队伍：玛拉妮蒸发（玛拉妮 / 希诺宁 / 班尼特 / 万叶）、超载（夏沃蕾 / 雷电将军 / 香菱 / 班尼特）、激化（艾尔海森 / 菲谢尔 / 纳西妲 / 久岐忍）、阿蕾奇诺蒸发（阿蕾奇诺 / 夜兰 / 班尼特 / 万叶）。

### 角色

- [x] 玛拉妮 `mualani`（水，纳塔，夜魂；鲨鲨撕咬蒸发主 C；2026-11-24，新增通用行走动作 `walk_<帧数>`）
- [x] 夏沃蕾 `chevreuse`（火，超载队减抗与攻击加成；2026-11-24）
- [x] 菲谢尔 `fischl`（雷，后台奥兹协同；2026-11-24，同时修正雷电恶曜之眼第 66 帧生效、锁面板命中的激化精通与黄金剧团后台加成按实时判断）
- [x] 艾尔海森 `alhaitham`（草，琢光镜，激化主 C；2026-11-24）
- [x] 阿蕾奇诺 `arlecchino`（火，生命之契；2026-11-24）

### 武器

- [x] 冲浪时光 `surfsup`（玛拉妮，2026-11-24）
- [x] 绝弦 `thestringless`（菲谢尔，2026-11-24）
- [x] 裁叶萃光 `lightoffoliarincision`（艾尔海森，2026-11-24）
- [x] 赤月之形 `crimsonmoonssemblance`（阿蕾奇诺，2026-11-24）

### 圣遗物

- [x] 如雷的盛怒 `thunderingfury`（2026-11-24）
- [x] 谐律异想断章 `fragmentofharmonicwhimsy`（2026-11-24）

### 引擎能力

- [x] 生命之契：获得、清除（受治疗抵消）、按生命之契数值增伤与触发装备（2026-11-24：`HealthState.bond`；同时新增角色自身附着，鼓舞领域的火元素可被万叶吸收）

### gcsim 对照

- [x] 玛拉妮蒸发与 gcsim 对照（2026-11-24：行走、冲刺跳跃与 6 命手法总伤均一致）
- [x] 超载队与 gcsim 对照（2026-11-24：−1.2%，二重毁伤弹锁面板时机与同帧附着先后）
- [x] 激化队与 gcsim 对照（2026-11-24：+0.2%，艾尔海森 −0.2%）
- [x] 阿蕾奇诺蒸发与 gcsim 对照（2026-11-24：−0.6%，余下差异为同帧附着先后）

## P9：复用现有角色的热门队（第三批，可与 gcsim 对照）

每队只需新增一名角色，其余队友已实现。gcsim 都已实现。

对照队伍：国际（达达利亚 / 香菱 / 班尼特 / 万叶）、莱欧斯利冻结（莱欧斯利 / 芙宁娜 / 万叶 / 申鹤）、克洛琳德激化（克洛琳德 / 菲谢尔 / 纳西妲 / 白术）、八重激化（八重神子 / 菲谢尔 / 纳西妲 / 万叶）。

### 角色

- [x] 达达利亚 `tartaglia`（水，断流标记与近战形态；单目标下只模拟一个断流目标；2026-11-24，新增队伍普攻等级加成 `normal_level_bonuses` 与按形态的协同延迟 `coordinated_variant`）
- [x] 莱欧斯利 `wriothesley`（冰，战技期间自身扣血强化普攻，沿用已有的角色自身扣血；2026-11-25，新增战技 / 冲刺后保留普攻段数 `combo_keys` 与全队攻速 `party_attack_speed`）
- [x] 克洛琳德 `clorinde`（雷，生命之契，沿用阿蕾奇诺已有的生命之契；2026-11-25）
- [x] 八重神子 `yaemiko`（雷，杀生樱后台协同；2026-11-25）

### 武器

- [x] 飞雷之弦振 `thunderingpulse`（达达利亚，2026-11-25）
- [x] 金流监督 `cashflowsupervision`（莱欧斯利，2026-11-25）
- [x] 赦罪 `absolution`（克洛琳德，2026-11-25）
- [x] 神乐之真意 `kagurasverity`（八重神子，2026-11-25）

### 圣遗物

- [x] 水仙之梦 `nymphsdream`（2026-11-25）

### gcsim 对照

- [x] 国际队与 gcsim 对照（2026-11-25：−0.1%，6 命达达利亚 −0.2%；达达利亚逐段一致，余下为万叶流风秋野同帧附着先后）
- [x] 莱欧斯利冻结与 gcsim 对照（2026-11-25：+1.5%；逐段一致，余下为爆发锁面板时机与一次碎冰；同时修正金流监督与突破四按任意来源的扣血叠层）
- [x] 克洛琳德激化与 gcsim 对照（2026-11-25：−0.05%，克洛琳德逐段一致；修正白术护盾刷新治疗时刻，绽放队改为 −0.5%）
- [x] 八重激化与 gcsim 对照（2026-11-25：0.0%，6 命 0.0%，全员逐段一致）
- [x] 八重神子「启示」变体（`revelation: true`；2026-12-02：星超导队八重 0 命 +0.02%、1–6 命 +0.01%，超导队 0.00%，原版激化队不变）
- [x] 莱欧斯利「启示」变体（`revelation: true`；2026-12-02：星超导队 `examples/gcsim/wriothesley_revelation_stellar_team.json`（莱欧斯利 / 阿罗夏 / 奥黛塔 / 珊德罗涅）0 命全员 0.00%，只改莱欧斯利命座时 1/2/4/6 命全员 0.00%；星超导三/五段、凌跃拳、辉映 +30%、启示一/二/四/六命；引擎新增角色钩子 `after_direct_hit`（直接月/星伤害命中后，星超导斥逐拳仍扣血）；原版同时改为重击与爆发施放时锁面板、普攻衔接不早于最后一次命中（冻结队不变））

## P10：纳塔第二批与燃烧 / 结晶队（可与 gcsim 对照）

补上燃烧和结晶晶片的实际用法（引擎已有燃烧层与晶片输出，但没有角色依赖它们）。

对照队伍：恰斯卡队（恰斯卡 / 欧洛伦 / 班尼特 / 茜特菈莉）、娜维娅队（娜维娅 / 香菱 / 班尼特 / 钟离）、燃烧队（基尼奇 / 艾梅莉埃 / 希诺宁 / 班尼特）。

### 角色

- [x] 恰斯卡 `chasca`（风，纳塔，夜魂；按队伍元素转化弹药；2026-11-25，夜魂加持结束时刻在动作开始时推算，用于下坠帧与长按截断）
- [x] 欧洛伦 `ororon`（雷，纳塔，夜魂迸发后协同；2026-11-25，新增夜魂性质伤害标记 `Skill.nightsoul`，已标注玛拉妮、玛薇卡、希诺宁、茜特菈莉、恰斯卡）
- [x] 娜维娅 `navia`（岩，碎晶层数来自结晶晶片）（2026-11-25；单人对照逐段与 gcsim 一致，晶弹 / 炮击 / 普攻三段按 gcsim 快照时刻锁定面板，新增 `ctx.freeze_stats`；重击未实现，gcsim 同）
- [x] 基尼奇 `kinich`（草，纳塔，夜魂）（2026-11-25；单人对照 +0.05%，环绕射击与迴猎贯鳞炮逐段一致，死角区按 gcsim 角度模型）
- [x] 艾梅莉埃 `emilie`（草，依赖燃烧状态）（2026-11-27；与 gcsim 单人对照（艾梅莉埃 + 班尼特，200 个种子平均）零命 −0.55%、六命 −0.13%，逐段与 gcsim 一致；三阶随机落点按对照站位的碰撞面积比例抽样，香韵按 gcsim 到期帧仍有效的规则每 150 帧产生）

### 武器

- [x] 裁断 `verdict`（娜维娅）（2026-11-27；与 gcsim 对照（娜维娅 + 行秋 / 钟离 / 班尼特，拾取晶片后第二发晶弹）一致（−0.00%），约印增伤在命中时读取、首次战技命中 0.2 秒后移除；中途切人时的岩共鸣差异来自对照脚本的拾取位置，已在 acaef57 修正）
- [x] 山王长牙 `fangofthemountainking`（基尼奇）（2026-11-27；与 gcsim 对照（基尼奇 + 班尼特 / 艾梅莉埃 / 行秋燃烧队）基尼奇 +0.00%，增伤在命中时读取层数，6 层独立计时；燃烧反应事件新增 `ongoing`，只在燃烧开始时计为「触发燃烧」（gcsim OnBurning 同），艾梅莉埃一命同步改用）
- [x] 柔灯挽歌 `lumidouceelegy`（艾梅莉埃）（2026-11-27；与 gcsim 对照（艾梅莉埃 + 班尼特，本项目 400 个种子 / gcsim 1000 次迭代平均）相对西风长枪的提升倍率 1.3341 / 1.3331；两边共同的 −3% 来自 `wait` 的起算时刻（gcsim 第 481 帧施放爆发，本项目第 500 帧）；两种触发都无间隔，增伤在命中时读取，触发层数的命中本身不享受）

### 圣遗物

- [x] 回声之林夜话 `nighttimewhispersintheechoingwoods`（2026-11-27；与 gcsim 对照（娜维娅 + 行秋 / 钟离 / 班尼特，两次拾取晶片并切人进出）+0.17%，四件套逐段一致：强化按 gcsim lastF 判定（在场拾取到护盾结束、退场或护盾结束后保留 1 秒、带护盾切入），月笼每 2 秒检查（新增 `ctx.moondrift`，未单独对照）；剩余的岩共鸣「护盾 +15%」快照差异已在 cdbca49 改为命中时判定，对照现为 −0.00%）
- [x] 未竟的遐思 `unfinishedreverie`（2026-11-27；与 gcsim 对照（艾梅莉埃 + 班尼特，本项目 300 个种子 / gcsim 1000 次迭代平均）相对无套装的提升倍率 1.3861 / 1.3900，四件套层数逐段一致（开场 5 层，每 30 帧检查燃烧，变化间隔严格大于 60 帧，实际每 90 帧变化一次，gcsim 同）；剩余差异来自艾梅莉埃同帧先后：燃烧开始的那一帧柔灯之匣的燃烧检查在班尼特命中之前，香韵晚 30 帧（见上方同帧结算顺序一项））

### 引擎能力

- [x] 结晶晶片拾取：晶片生成后按 gcsim 的拾取规则计入当前场上角色，并发出拾取事件（娜维娅碎晶、裁断约印、回声之林夜话使用）（2026-11-25；`pick_up_crystallize` 指令与 `auto_crystallize_pickup`，拾取产生 `ShieldEvent(shield_type='crystallize')`）

### gcsim 对照

- [x] 恰斯卡队与 gcsim 对照（2026-11-27；`examples/gcsim/chasca_team.json`，恰斯卡 / 欧洛伦（绝弦，本项目未实现西风猎弓） / 茜特菈莉 / 班尼特，本项目 200 个种子 / gcsim 1000 次迭代平均：班尼特五命时总伤 −0.19%（恰斯卡 −0.42%、欧洛伦 +1.5%、班尼特 −1.9%），逐段与反应伤害接近；修正欧洛伦超音灵眼在 9 秒到期帧仍攻击（共 9 次，四命 12 次，gcsim 状态到期帧仍有效），茜特菈莉白曜护盾改在战技第 37 帧展开（gcsim addShield，晚于黑曜星魔命中，祈星手表增伤不再作用于该次命中）；班尼特六命时总伤 −1.75%，来自 gcsim 把六命火元素伤害加成给了包括弓角色在内的所有场上角色，本项目按上游描述只给单手剑、双手剑、长柄武器角色，保留现状）
- [x] 娜维娅队与 gcsim 对照（2026-11-27；`examples/gcsim/navia_team.json`，娜维娅（裁断、回声之林夜话） / 香菱（6 命） / 班尼特（6 命） / 钟离：总伤 +0.00%，娜维娅、香菱、班尼特逐段一致，结束能量的种子平均一致；修正钟离长按的玉璋护盾在同帧两段命中之后形成（gcsim addJadeShield，改前长按伤害与岩脊初始伤害吃到护盾减抗与坚定之岩，钟离 +4.5%），胡桃队、希诺宁低转化队的钟离差异同步降到 +0.3%；剩余钟离 +0.2% 为长按伤害同帧触发的千岩牢固被岩脊初始伤害吃到（同帧结算顺序）；gcsim 默认不拾取辣椒，对照关闭 `chili_pickup`；爆发后用 `walk_90` 代替等待，避开 `wait` 起算差异）
- [x] 燃烧队与 gcsim 对照（2026-11-27；`examples/gcsim/burning_team.json`，基尼奇（山王长牙、黑曜秘典） / 艾梅莉埃（柔灯挽歌、未竟的遐思） / 希诺宁 / 班尼特（5 命），本项目 300 个种子 / gcsim 3000 次迭代平均：总伤 +0.12%（基尼奇 +0.0%、艾梅莉埃 +0.2%、希诺宁与班尼特一致），每跳燃烧伤害与三阶命中次数一致；修正燃料耗尽后、旧周期下一跳之前重新触发的燃烧未重新计时（改前沿用旧节奏，第九跳的跳过也不重新计数，燃烧多约 3.5%）；去掉艾梅莉埃爆发的确定性手法 −0.00%，只剩一跳燃烧归属不同：gcsim 附着冷却在第 `icd_frames - 1` 帧重置（ICDGroupResetTimer − 1），本项目在第 `icd_frames` 帧（`tests/test_battle_adapters.py` 锁定 150 帧边界）；gcsim 的 −1 自其首个提交起就存在、没有出处，游戏按 2.5 秒连续计时，保留本项目「满 `icd_frames` 帧才重置」的规则，作为已知差异）

## P11：挪德卡莱第二批（月结晶 / 星反应，可与 gcsim 对照）

月结晶目前只有哥伦比娅能开启；星超导、星扩散还没有专门的雷、风输出角色。下列角色 gcsim 都已实现。

对照队伍：月结晶队（兹白 / 叶洛亚 / 哥伦比娅 / 芙宁娜）、月感电队换风位（菲林斯 / 伊涅芙 / 哥伦比娅 / 雅珂达）、星反应队（阿罗夏 / 布伦妮 / 奥黛塔 / 沃雅妮莎）。

### 角色

- [x] 兹白 `zibai`（岩，开启月结晶，月结晶主 C）（2026-11-28；与 gcsim 对照 `examples/gcsim/zibai_team.json`（兹白 / 哥伦比娅 / 芙宁娜 / 行秋，本项目 100 个种子 / gcsim 300 次迭代平均）0、1、2 命总伤 +0.32% / +0.31% / +0.42%，兹白逐段与 gcsim 一致，结束能量一致；4、6 命 +1.9% / +1.5%，来自 gcsim 的模式普攻与第四段额外伤害按普攻等级取倍率（本项目按上游参数所属的战技等级，三命起 +3 级），四命月涣华、六命擢升逐段一致；各角色的伤害分摊不同：本项目月结晶反应伤害按贡献者分摊，gcsim 记在最后触发者名下；对照中哥伦比娅改用西风秘典，因为帷间夜曲在本项目作为月反应伤害贡献者即触发，gcsim 要求是攻击归属者（已知差异）；引擎新增月笼谐奏的 `on_reaction_state` 通知（`moondrift_harmony`）、按状态保留普攻段数的 `BattleAdapter.keep_combo`，直接月/星伤害命中也调用施法者适配器的 `resolved`（修正前灵驹飞踏第二段与第四段额外伤害不能产球、积攒浮光）；天地忽然身的 0 伤害物理命中未模拟，下落攻击帧数暂定）
- [x] 叶洛亚 `illuga`（岩，月兆辅助，强化月结晶）（2026-11-28；与 gcsim 对照 `examples/gcsim/lunar_crystallize_team.json`（兹白 / 叶洛亚（西风长枪、纺月的夜歌） / 哥伦比娅 / 芙宁娜，本项目 100 个种子 / gcsim 300 次迭代平均）0、1、2、4、6 命总伤 +0.07% / −0.04% / +0.18% / +0.21% / +0.26%，长按战技 −0.52%；叶洛亚战技、长按、爆发与二命阿咚逐段与 gcsim 一致，命中次数一致，结束能量一致；引擎新增：月笼计入岩元素共鸣（`ActionRequest.moondrift`，gcsim 有护盾或月笼即生效）、月笼形成的 `on_reaction_state` 通知（`moondrift_created`，按 gcsim 一次生成 3 个岩元素创造物计夜莺之歌层数）、月兆·满辉「擢升之辉」队伍加成每 60 帧按施法者当前属性刷新，任意角色施放战技或爆发时重置刷新链（gcsim 同样冻结数值，修正前直接与反应月结晶 −0.4%）；各角色伤害分摊不同来自月结晶反应伤害的归属（同兹白条目）；四命按状态判定当前场上角色，未模拟 gcsim 的 1.1 秒刷新；突破一在爆发第 48 帧授予；下落攻击帧数暂定）
- [x] 雅珂达 `jahoda`（风，月兆辅助）（2026-11-28；与 gcsim 对照 `examples/gcsim/jahoda_lunar_charged_team.json`（菲林斯 / 哥伦比娅 / 雅珂达（西风猎弓、纺月的夜歌） / 伊涅芙，本项目 100 个种子 / gcsim 300 次迭代平均）0、1、2、4、6 命总伤（不含协调器）+0.70% / −0.02% / −0.03% / +0.13% / −0.23%；gcsim 的 `a1DmgMult` 未初始化，非火元素突破一时协调器伤害恒为 0，故对照排除协调器（协调器单独对照火元素队，按吸收时的攻击力固定后逐段一致）；雅珂达秘藏瓶、猫猫球、爆发与扩散逐段与 gcsim 一致，结束能量一致；各角色伤害分摊不同来自月感电反应伤害的归属；引擎新增：`BattleAdapter.hold_action`（引导类动作持续到条件满足，掠影追袭持续到秘藏瓶清空）、`BattleContext.start_cooldown`（冷却在清空时开始）、`HealingEffect.target='member'`（治疗指定角色，突破四额外治疗）；伊涅芙须排在队伍最后（gcsim 支离轮光只加成排在持有者之前的角色）；烟雾弹不模拟；下落攻击帧数暂定）
- [x] 阿罗夏 `alyosha`（雷，星超导）（2026-12-01；与 gcsim 对照 `examples/gcsim/alyosha_stellar_team.json`（茜特菈莉 / 阿罗夏（西风长枪、如雷的盛怒） / 奥黛塔 / 珊德罗涅）0、1、2、4、6 命总伤与各角色伤害均为 0.00%；弋猎印记命中后 6 帧结算，轰霆猎场首跳 79 帧、每 118 帧一次，图加林延后 39 帧；引擎修正：星辉计数的同角色冷却由 6 帧改为 7 帧（gcsim 状态到期当帧仍有效），修正后奥黛塔伤害由 +1.8% 变为一致；珊德罗涅结束能量偏低为既有差异；印记与猎者之准持续时间按本地数据 15 秒（gcsim 902 帧）；下落攻击帧数暂定）
- [x] 布伦妮 `prune`（风，星扩散）（2026-12-01；与 gcsim 对照 `examples/gcsim/prune_stellar_team.json`（奥黛塔 / 阿罗夏 / 布伦妮（神乐之真意、翠绿之影） / 珊德罗涅）0、1、2 命总伤 0.00%，4 命 −0.16%（gcsim 四命弹跳用 `QueueAttackWithSnap` 复用誓锤的快照，快照已含攻击修正，命中时又加一次，神乐之真意的战技与元素增伤计了两次；来自突破一誓锤的弹跳一致），6 命 −0.68%（寻猎持续时间按本地数据 12 秒，gcsim 为 813−57=756 帧，按 756 帧时为 −0.14%；其余为 gcsim 角色任务队列先于核心任务队列，同帧的阿罗夏普攻先于六命检查结算）；布伦妮自身各段伤害（除上述弹跳）逐段一致，各角色分摊不同来自星扩散反应伤害的归属（既有差异）；魔导·秘仪另以香菱 / 布伦妮 / 砂糖 / 钟离对照，布伦妮 0、6 命逐段一致（6 命仅弹跳的上述差异）；振铃鼓舞为 gcsim 的攻击修正，锁面板的攻击（旋火轮）命中时仍实时生效，机制标记 `snapshot: live`；重新施放计入 `skill_casts`（gcsim OnSkill，神乐之真意叠层）；扩散事件按布伦妮同帧最近一次命中对应到触发它的攻击；布伦妮结束能量高约 0.8 来自普攻回能（gcsim 为概率）；重新施放窗口按描述 6 秒（gcsim 364 帧）；gcsim 的 `wait` 自动作可衔接帧起算而本项目自动作结束起算，对照手法避免中途等待；下落攻击帧数暂定）

### 武器

- [x] 朏魄含光 `lightbearingmoonshard`（兹白）（2026-12-01；与 gcsim 对照 `examples/gcsim/lunar_crystallize_moonshard_team.json`（月结晶队，兹白换用朏魄含光精炼 1，本项目 100 个种子 / gcsim 300 次迭代平均）总伤 +0.00%，兹白灵驹飞踏、爆发与第四段的直接月结晶逐段一致，反应月结晶命中次数 20.29 / 20.53（抽样差异）；防御力提升常驻；施放战技时装备者须为场上角色（gcsim 同），之后 5 秒装备者参与的月结晶反应伤害（含直接月结晶）提升，只加成装备者的贡献）

### gcsim 对照

- [x] 月结晶队与 gcsim 对照（2026-12-01；`examples/gcsim/lunar_crystallize_moonshard_team.json`，兹白（朏魄含光） / 叶洛亚 / 哥伦比娅 / 芙宁娜全员同命座，暴击率拉满，本项目 100 个种子 / gcsim 300 次迭代平均：0、1、2、4、6 命总伤 +0.09% / −0.23% / −0.27% / +1.96% / +1.74%；4、6 命的差异来自兹白条目中的已知差异（gcsim 月转时隙普攻与第四段额外伤害按普攻等级取倍率，本项目按战技等级，三命起 +3 级），其余直接月结晶各段逐段一致；反应月结晶的命中次数受随机过程影响，单个种子会偏离 gcsim 平均约 1 次（单种子 0 命 −0.38%、1 命 −1.50%），对照须按多种子平均；各角色伤害分摊不同来自月结晶反应伤害的归属（既有差异），结束能量多种子平均一致（单个种子叶洛亚低约 2，来自西风长枪的概率产球））
- [x] 月感电队（雅珂达）与 gcsim 对照（2026-11-28：见雅珂达条目，0 命不含协调器 +0.70%）
- [x] 星反应队与 gcsim 对照（2026-12-01；沃雅妮莎 gcsim 未实现，由桑多涅代替：`examples/gcsim/stellar_reaction_team.json`，奥黛塔 / 阿罗夏 / 布伦妮 / 桑多涅全员同命座，0、1、2、4、6 命总伤 0.00% / 0.00% / −0.19% / +0.43% / +0.76%，逐项原因见 BATTLE.md 对照表；修正桑多涅二命：每次发射冷凝射线时先叠层再结算（描述「本次解算期间发射的所有冷凝射线」，gcsim 同；改前首道射线只有 40%，2 命 −1.0%）；末段改为单次战技：2 命阿罗夏与桑多涅时星超导先消耗冰附着，战技不触发扩散、不开启重新施放，本项目会因冷却报错而 gcsim 等待冷却；沃雅妮莎本身仍无法对照）

## P12：其余五星角色（gcsim 均已实现）

每完成一名角色，挑一支队友都已实现的常见队伍与 gcsim 对照，并在本节末尾补一条对照记录。专武列在 P14。

### 蒙德 / 璃月

- [x] 琴 `jean`（风）（2026-12-02；长按风压剑 `skill[hold=N]` 与一命、爆发 `burst[enter=N,enter_delay=M]`、领域展开治疗 / 持续治疗 / 离开伤害、突破一抽样治疗、突破四、二命攻速、四命减抗、六命减伤；引擎新增自身扩散 `ctx.self_swirl`（gcsim `ReactWithSelf`），物理段推进附着冷却计数，翠绿之影随扩散伤害减抗）
- [x] 迪卢克 `diluc`（火）（2026-12-02；逆焰之刃三段与连续施放窗口（`skill` 按段解析为 skill_2 / skill_3，计入战技施放）、黎明斩击 / 持续伤害 / 爆裂（`burst[dot=N,explosion=0|1]`，默认同 gcsim 的敌人位置）、命中时判断的火元素附魔、第 100 帧锁面板、突破四、一命（显式声明敌人生命值）、二命受击叠层、四命节奏增伤、六命连击与攻速；重击 gcsim 未实现，帧数据用暂定默认值；突破一（体力）不模拟。圣遗物沿用已实现的炽烈的炎之魔女，P16 无需新增）
- [x] 刻晴 `keqing`（雷）（2026-12-02；星斗归位两段与雷楔标记、`skill_recast` 不受战技冷却限制且计入 `skill_casts`、雷楔期间重击触发两段雷暴连斩、天街巡游 10 段保留命中与 4 次附着、突破一雷元素附魔（可被班尼特六命覆盖）、突破四暴击与充能、一命两段先于斩击结算并与斩击共用附着冷却、二命受雷影响敌人普攻/重击 50% 产球（成功才进 5 秒冷却）、四命雷反应攻击力、六命四项独立雷伤（首段战技刷新，与 gcsim 一致）；下落攻击帧取自 gcsim；长按瞄准方向与突破三不模拟；同期完成 P16 圣遗物平息鸣雷的尊者）
- [x] 可莉 `klee`（火）（2026-12-02；普攻三段 9 帧延迟与提前取消出手、重击 14 帧省前摇与第 61/47 帧锁面板消耗爆裂火花、蹦蹦炸弹两次充能与 `skill[bounce,mine,mine_delay,release]`（含 `release=0` 接爆发取消）、轰轰火花第 100 帧锁面板与 6 波次 3～5 段、突破一 50% 爆裂火花（不刷新、成功才进 5 秒冷却）、突破四重击暴击全队回能、一命递增概率（初始 0%/+8%/重置 10%）火花攻击、二命诡雷 −23% 防御力、四命退场 555% 火元素爆炸、六命 25 秒全队 10% 火伤与每 3 秒队友回能；下落攻击帧取自 gcsim（支持 `collision=0|1`）；引擎新增 `BattleContext.next_category` 供 `adjust_timing` 读取下一前台动作类别；体力与突破三不模拟）
- [x] 莫娜 `mona`（水）（2026-12-02；普攻四段与重击 14 帧省前摇、虚实流动替代冲刺 `dash[f=N]`（0 伤害 1U 水附着、突破一 2 秒自动虚影 50% 爆裂、六命每 60 帧叠层至多 +180% 重击增伤且命中清零）、水中幻愿点按与长按（`skill_hold` / `skill[hold=1]`，第 0 帧锁面板 4 跳 + 爆裂、爆裂产 3/4 球）、星命定轨泡影与星异（冻结延长与冻结结束自动破泡、8 秒到期破泡、1 帧后 2U 爆发伤害共用爆发附着冷却、`snapshot: live` 星异增伤与四命暴击率）、突破四充能转水伤、一命 1 帧延迟 8 秒水反应 +15%、二命普攻 20% 53 帧后自动重击；引擎新增 `BattleContext.enemy_auras` 与 `frozen_until`；非魔女会标准版对应本地数据，体力/嘲讽/突破三与一命冻结延长不模拟；下落攻击帧暂定）
- [x] 七七 `qiqi`（冰）（2026-12-02；普攻五段（三/四段两击）、重击两击与下落攻击（取自 gcsim，支持 `collision=0|1`）、寒病鬼差第 0 帧激活 901 帧（支持第 5/6 帧跳/闪取消保留命中）与第 32 帧锁面板（4 跳持续治疗 + 9 跳周期伤害，普攻/重击命中按锁定面板全队治疗，原版战技不产球）、救苦度厄第 40 帧施加 15 秒度厄真符与第 82 帧 2U 冰伤（受击 61 帧冷却实时治疗攻击者）、突破一 8 秒 +20% 受治疗加成、突破四普攻/重击 50% 几率 30 秒冷却施加 6 秒度厄真符（不覆盖更长标记）、一命寒病鬼差命中度厄真符回 2 能、二命对冰/冻结敌人普攻/重击 +15%（`snapshot: live`）；引擎新增 `BattleContext.run_effects(..., snapshot=...)` 与 `freeze_stats()` 返回快照以支持锁面板后台治疗；标准非启示版对应本地描述，体力、四命降攻、六命复苏与突破三不模拟）
- [x] 七七「启示」变体（`revelation: true`；2026-12-02：星超导队 `examples/gcsim/qiqi_revelation_stellar_team.json`（七七 / 阿罗夏 / 奥黛塔 / 珊德罗涅）0、1、2、4、6 命总伤与各角色均为 0.00%；协同攻击、15 秒冷却、产球、辉映·星耀反应增伤、爆发星超导伤害、启示突破四与一/二/四/六命；星反应的附加基础伤害改为在反应倍率之后加算（KQM 公式、gcsim FlatDmg；沃雅妮莎领唱 / 重唱的星扩散附加伤害随之变化）；原版海染队七七不变（gcsim 侧海染泡沫数随机）
- [x] 温迪 `venti`（风；单目标下聚怪不模拟）（2026-12-02；普攻六段（一/四段两击，支持 `travel`）、瞄准射击与满蓄力瞄准（放箭第 15/86 帧锁面板，一命两枚 33% 分裂箭）、高天之歌点按/长按（`skill_hold` / `skill[hold=1]`，第 0 帧锁面板、2U 风伤无附着冷却、分别产 3/4 球）、风神之诗（第 104 帧锁面板、第 106 帧起 20 跳风伤 1 秒/3 击、第 178 帧起每 18 帧检查火>水>雷>冰元素转化并当帧起 15 跳转化附加伤害、第 574 帧突破四为温迪及对应元素队友各回 15 能）、二命战技降风/物抗 12% 10 秒（滞空额外降抗不模拟，同 gcsim）、四命在场吃球 +25% 风伤 10 秒、六命爆发降风抗与转化元素抗性各 20% 10 秒；高空下落帧取自 gcsim，低空下落与下坠期间暂定；原版技能对应本地描述，聚怪、突破一上升气流与突破三滑翔体力不模拟）
- [ ] 阿贝多 `albedo`（岩）
- [ ] 魈 `xiao`（风）
- [ ] 优菈 `eula`（冰，物理）

### 稻妻

- [ ] 宵宫 `yoimiya`（火）
- [ ] 埃洛伊 `aloy`（冰）
- [ ] 荒泷一斗 `aratakiitto`（岩）
- [ ] 神里绫人 `kamisatoayato`（水）
- [ ] 梦见月瑞希 `yumemizukimizuki`（风）

### 须弥

- [ ] 提纳里 `tighnari`（草）
- [ ] 赛诺 `cyno`（雷）
- [ ] 流浪者 `wanderer`（风）
- [ ] 迪希雅 `dehya`（火）

### 枫丹

- [ ] 林尼 `lyney`（火）
- [ ] 闲云 `xianyun`（风）
- [ ] 千织 `chiori`（岩）
- [ ] 希格雯 `sigewinne`（水）

### 纳塔 / 挪德卡莱

- [ ] 瓦雷莎 `varesa`（雷，纳塔，夜魂）
- [ ] 杜林 `durin`（火）

### gcsim 对照记录

- 琴：`examples/gcsim/jean_national_team.json`（香菱 6 命 / 班尼特 6 命 / 行秋 6 命 / 琴，西风剑、翠绿之影；100 次）0、1、2 命总伤 +0.06%，4、6 命 +0.05%；琴、香菱、班尼特逐段一致（琴 0.00%）。领域每次持续治疗对班尼特火元素自身附着的自身扩散（5 帧后火扩散伤害并附着，翠绿之影随扩散伤害降低火抗）与 gcsim 一致；行秋 +0.27% 为同帧两柄剑雨的二命减抗先后（原有差异）；2 命起总帧数多 1 帧（攻速取整）；香菱结束能量低约 4 点，HEAD 上国家队对照同样存在（微粒随机与拾取时机，原有）。
- 迪卢克：`examples/gcsim/diluc_vaporize_team.json`（迪卢克，判决、炽烈的炎之魔女 / 行秋 6 命 / 班尼特 6 命 / 万叶，蒸发；100 次）0、1、2 命总伤 +0.11%（迪卢克 0.00%，一命默认不声明敌人生命值、二命无受击，与 gcsim 一致），4 命 +0.10%（迪卢克 0.00%），6 命 −2.46%（迪卢克 0.00%，含连击不重置与攻速；总帧数多 1 帧；行秋 −9.1%：gcsim 的卡肉把行秋爆发延长到第 1193 帧（本项目不模拟卡肉，第 1159 帧结束），迪卢克第 1189 帧的第三段普攻在 gcsim 多触发一轮 3 柄剑雨）。对照中发现并修正：逆焰之刃第二、三段计入炎之魔女的战技层数（`skill_casts`）；黎明火之鸟默认只命中 4 次持续伤害（gcsim 敌人位置）；万叶流风秋野附加元素伤害与风元素持续伤害的同帧先后（gcsim 未反应的附着延到帧末，修正前行秋 +10.6%，其他含万叶的对照不受影响）。行秋 +0.4% 为同帧剑雨减抗先后（原有）。
- 刻晴：`examples/gcsim/keqing_aggravate_team.json`（菲谢尔 6 命 / 刻晴，雾切之回光、平息鸣雷的尊者 / 白术 / 万叶，激化；100 次，无失败动作）0、1、2、4、6 命总伤 +0.70% / +0.69% / +0.72% / +0.74% / +0.75%，菲谢尔、白术、万叶均为 +0.00%；刻晴换如雷的盛怒时 0、1、2、4、6 命总伤 +0.04% / +0.03% / +0.07% / +0.07% / +0.08%（刻晴 +0.08%～+0.20%，仅单种子产球随机影响雾切未满能层数），雷楔、再次施放斩击、一命先于斩击结算与共用附着冷却、重击雷暴连斩、天街巡游 10 段、突破一附魔、突破四、二命微粒、四命、六命四项独立叠层均逐段一致；平息鸣雷的尊者四件套的 +1.7%～+1.8% 全部来自白术清除雷附着后仅剩原激化时的 3 次雷元素命中：gcsim 把未反应的附着延到帧末、该次命中不触发平雷，本项目在命中前按本次附着后的状态判定（同冰风迷途的勇士，P6 已知差异），其余含无雷附着物理段与爆发第 2 段在内的逐段均一致。
- 可莉：`examples/gcsim/klee_monopyro_team.json`（班尼特 5 命 / 万叶 / 香菱 6 命（关闭辣椒拾取） / 可莉，万世流涌大典、炽烈的炎之魔女，纯火；本项目 100 种子 vs gcsim 500 次迭代，无失败动作）0、1、2、4、6 命总伤 +0.12% / +0.50% / +0.45% / +0.46% / +0.65%，0/1 命三名队友均为 +0.00%，四名角色结束能量一致（含六命万叶每 3 秒回能）；可莉的普攻延迟与提前取消、重击省前摇与爆裂火花、战技 `release=0` 接爆发取消与两次充能、轰轰火花 6 波次与锁面板、突破四、一命递增概率、四命退场爆炸、六命全队火伤与回能均逐段一致；余下微小差异来自苍古自由之誓普攻/重击 +16% 增伤在 gcsim 属命中时判断（影响第 888/906 帧两次命中）、二命减防按本地数据 23%（gcsim 为 23.3%，队友 −0.02%～−0.05%）与第 800 帧同帧第二枚诡雷立即吃到减防（P6 已知差异）；班尼特 6 命时 gcsim 给法器角色 15% 火伤，故对照采用班尼特 5 命。
- 莫娜：`examples/gcsim/mona_vape_team.json`（班尼特 5 命 / 万叶 / 香菱 6 命（关闭辣椒拾取） / 莫娜，万世流涌大典、绝缘之旗印，`hexerei=0`，1383/1383 帧，无失败动作）0 命与 1 命总伤及四名角色均为 +0.00%，2、4（暴击率 50% 验证四命）、6 命（40 种子 vs 500 次）总伤 +0.25% / −0.05% / +0.44%（验证长按战技、突破四、泡影/星异、一命蒸发与水扩散 1 帧延迟、二命自动重击、四命暴击率、六命 `dash[f=180]` 满层与突破一虚影；注：gcsim 的 `c6Src` 零值初始化导致首段冲刺不触发六命，对照手法中先接一次短冲刺）。另以永冻队 `examples/gcsim/mona_freeze_team.json`（申鹤 / 万叶 / 莫娜讨龙千岩 / 神里绫华，无失败动作）验证冻结延长泡影与冻结结束自动破泡：莫娜 0 命 +0.00%、万叶 +0.00%，总伤 +1.42%（仅申鹤战技与爆发第 11/17 跳的 1 帧边界差）。
- 七七：`examples/gcsim/qiqi_taser_team.json`（行秋 6 命 / 万叶 / 菲谢尔 6 命，`hexerei=0` / 七七，雾切之回光、海染砗磲，`revelation=0`，1582/1582 帧，无失败动作）0、1、2、5、6 命总伤 +0.61% / +0.66% / +0.61% / +0.63% / +0.68%，其中七七 0/2 命均为 +0.00%（286762 / 286762、289090 / 289090），1/5/6 命 +0.22% / +0.10% / +0.31%（仅第 5 轮海染泡沫受突破四 50% 抽样影响），战技初段、9 跳寒病鬼差、爆发、5 段普攻、重击、5 轮海染泡沫与超导均逐段一致，一命 9 次回能（+18.0 能量）一致；另以未满 3 万治疗上限的配装核对海染泡沫 122366 / 122366（+0.00%），验证第 32 帧锁面板治疗、度厄真符实时治疗与突破一 +20% 受治疗加成完全一致。
- 温迪：`examples/gcsim/venti_overload_team.json`（班尼特 5 命 / 香菱 6 命（关闭辣椒拾取） / 菲谢尔 6 命，`hexerei=0` / 温迪，绝弦、翠绿之影，1467/1467 帧，无失败动作）0、1、2、4、6 命总伤 +1.42% / +1.40% / +1.36% / +1.30% / +1.19%，其中温迪 0 命 −0.00%（268613 / 268613）、1/2/4 命 −0.03%（仅一命分裂箭按本地描述 33% vs gcsim 1/3）、6 命 −0.10%（首跳火转化扩散与六命减抗同帧顺序），香菱全命座均为 +0.00%（含六命 −20% 火抗）；战技点按/长按、满蓄力瞄准锁面板、爆发 20 跳风伤与 15 跳火转化、9 次火扩散、突破四回能、二命减抗、四命吃球风伤与六命双减抗均逐段一致；总伤差异来自菲谢尔与班尼特既有项。

## P13：其余四星角色（gcsim 均已实现）

护盾系统已接入（2026-11-28）：标“护盾”的角色按 EXTENDING.md 的护盾一行发出 `ShieldEvent`（元素、基础吸收量、持续时间），按帧战斗即可吸收伤害、被击破并发出 `ShieldEndEvent`。

### 蒙德

- [ ] 安柏 `amber`（火）
- [ ] 芭芭拉 `barbara`（水）
- [ ] 凯亚 `kaeya`（冰）
- [ ] 丽莎 `lisa`（雷）
- [ ] 诺艾尔 `noelle`（岩，护盾）
- [ ] 雷泽 `razor`（雷）
- [ ] 迪奥娜 `diona`（冰，护盾）
- [ ] 罗莎莉亚 `rosaria`（冰）
- [ ] 米卡 `mika`（冰）

### 璃月

- [ ] 北斗 `beidou`（雷，护盾）
- [ ] 重云 `chongyun`（冰）
- [ ] 凝光 `ningguang`（岩）
- [ ] 辛焱 `xinyan`（火，护盾）
- [ ] 烟绯 `yanfei`（火）
- [ ] 云堇 `yunjin`（岩）
- [ ] 瑶瑶 `yaoyao`（草）
- [ ] 嘉明 `gaming`（火）

### 稻妻

- [ ] 早柚 `sayu`（风）
- [ ] 九条裟罗 `kujousara`（雷）
- [ ] 托马 `thoma`（火，护盾）
- [ ] 五郎 `gorou`（岩）
- [ ] 鹿野院平藏 `shikanoinheizou`（风）
- [ ] 绮良良 `kirara`（草，护盾）

### 须弥

- [ ] 柯莱 `collei`（草）
- [ ] 多莉 `dori`（雷）
- [ ] 坎蒂丝 `candace`（水）
- [ ] 莱依拉 `layla`（冰，护盾）
- [ ] 珐露珊 `faruzan`（风）
- [ ] 卡维 `kaveh`（草）
- [ ] 赛索斯 `sethos`（雷）

### 枫丹

- [ ] 菲米尼 `freminet`（冰）
- [ ] 琳妮特 `lynette`（风）
- [ ] 夏洛蒂 `charlotte`（冰）

### 纳塔

- [ ] 卡齐娜 `kachina`（岩，夜魂）
- [ ] 伊安珊 `iansan`（雷，夜魂）
- [ ] 伊法 `ifa`（风，夜魂）

## P14：其余五星武器（gcsim 均已实现）

括号内是对应角色（专武）。

**单手剑**

- [ ] 风鹰剑 `aquilafavonia`
- [ ] 斫峰之刃 `summitshaper`（护盾下效果翻倍；按帧战斗用护盾系统判定，显式接口用 `shielded`）
- [ ] 磐岩结绿 `primordialjadecutter`
- [ ] 波乱月白经津 `harangeppakufutsu`（神里绫人）
- [ ] 有乐御簾切 `urakumisugiri`（千织）
- [ ] 黑蚀 `athameartis`（杜林）
- [ ] 星锋剑 `exaiphanesblade`
- [ ] 白湖冬羽 `whitelakefrostfeather`

**双手剑**

- [ ] 天空之傲 `skywardpride`
- [ ] 狼的末路 `wolfsgravestone`
- [ ] 无工之剑 `theunforged`（护盾下效果翻倍；按帧战斗用护盾系统判定，显式接口用 `shielded`）
- [ ] 松籁响起之时 `songofbrokenpines`（优菈）
- [ ] 赤角石溃杵 `redhornstonethresher`（荒泷一斗）
- [ ] 苇海信标 `beaconofthereedsea`（迪希雅）
- [ ] 狼的武功歌 `gestofthemightywolf`

**长柄武器**

- [ ] 和璞鸢 `primordialjadewingedspear`（魈）
- [ ] 天空之脊 `skywardspine`
- [ ] 贯虹之槊 `vortexvanquisher`（护盾下效果翻倍；按帧战斗用护盾系统判定，显式接口用 `shielded`）
- [ ] 赤沙之杖 `staffofthescarletsands`（赛诺）
- [ ] 灾悔 `disasterandremorse`

**弓**

- [ ] 天空之翼 `skywardharp`
- [ ] 终末嗟叹之诗 `elegyfortheend`（温迪）
- [ ] 冬极白星 `polarstar`（达达利亚）
- [ ] 猎人之径 `hunterspath`（提纳里）
- [ ] 最初的大魔术 `thefirstgreatmagic`（林尼）
- [ ] 白雨心弦 `silvershowerheartstrings`（希格雯）
- [ ] 黎明破晓之史 `thedaybreakchronicles`
- [ ] 霜结的誓金枝 `goldenfrostboundoath`

**法器**

- [ ] 四风原典 `lostprayertothesacredwinds`
- [ ] 天空之卷 `skywardatlas`
- [ ] 尘世之锁 `memoryofdust`（护盾下效果翻倍；按帧战斗用护盾系统判定，显式接口用 `shielded`）
- [ ] 图莱杜拉的回忆 `tulaytullahsremembrance`（流浪者）
- [ ] 碧落之珑 `jadefallssplendor`（白术）
- [ ] 鹤鸣余音 `cranesechoingcall`（闲云）
- [ ] 溢彩心念 `vividnotions`（梦见月瑞希）
- [ ] 真语秘匣 `reliquaryoftruth`（奈芙尔）
- [ ] 尘光七谕 `angelosheptades`

## P15：其余四星武器（除特别注明外 gcsim 均已实现）

**单手剑**

- [ ] 黑岩长剑 `blackclifflongsword`
- [ ] 匣里龙吟 `lionsroar`
- [ ] 试作斩岩 `prototyperancour`
- [ ] 宗室长剑 `royallongsword`
- [ ] 降临之剑 `swordofdescension`
- [ ] 黑剑 `theblacksword`
- [ ] 笛剑 `theflute`
- [ ] 腐殖之剑 `festeringdesire`
- [ ] 暗巷闪光 `thealleyflash`
- [ ] 天目影打刀 `amenomakageuchi`
- [ ] 辰砂之纺锤 `cinnabarspindle`
- [ ] 笼钓瓶一心 `kagotsurubeisshin`
- [ ] 「一心传」名刀 `prizedisshinblade`（三种形态 `prizedisshinblade-01/-02`；gcsim 未实现）
- [ ] 原木刀 `sapwoodblade`
- [ ] 西福斯的月光 `xiphosmoonlight`
- [ ] 东花坊时雨 `toukaboushigure`
- [ ] 海渊终曲 `finaleofthedeep`
- [ ] 船坞长剑 `thedockhandsassistant`
- [ ] 水仙十字之剑 `swordofnarzissenkreuz`
- [ ] 息燧之笛 `fluteofezpitzal`
- [ ] 弥坚骨 `sturdybone`
- [ ] 厄水之祸 `calamityofeshu`
- [ ] 织月者的曙色 `moonweaversdawn`
- [ ] 谧音吹哨 `serenityscall`
- [ ] 引火之源 `emberwell`
- [ ] 熔猎异端之刃 `hereticsmoltenblade`
- [ ] 新枝 `newbough`
- [ ] 银釭 `silverlight`

**双手剑**

- [ ] 黑岩斩刀 `blackcliffslasher`
- [ ] 西风大剑 `favoniusgreatsword`
- [ ] 试作古华 `prototypearchaic`
- [ ] 雨裁 `rainslasher`
- [ ] 宗室大剑 `royalgreatsword`
- [ ] 祭礼大剑 `sacrificialgreatsword`
- [ ] 螭骨剑 `serpentspine`
- [ ] 钟剑 `thebell`
- [ ] 白影剑 `whiteblind`
- [ ] 雪葬的星银 `snowtombedstarsilver`
- [ ] 千岩古剑 `lithicblade`
- [ ] 桂木斩长正 `katsuragikirinagamasa`
- [ ] 衔珠海皇 `luxurioussealord`
- [ ] 恶王丸 `akuoumaru`
- [ ] 森林王器 `forestregalia`
- [ ] 玛海菈的水色 `makhairaaquamarine`
- [ ] 饰铁之花 `mailedflower`
- [ ] 聊聊棒 `talkingstick`
- [ ] 浪影阔剑 `tidalshadow`
- [ ] 便携动力锯 `portablepowersaw`
- [ ] 「究极霸王超级魔剑」 `ultimateoverlordsmegamagicsword`
- [ ] 撼地者 `earthshaker`
- [ ] 硕果钩 `fruitfulhook`
- [ ] 拾慧铸熔 `flameforgedinsight`
- [ ] 万能钥匙 `masterkey`
- [ ] 救赎之斩 `bladeofatonement`
- [ ] 金律铸影 `forgedbythegoldenmelody`

**长柄武器**

- [ ] 黑岩刺枪 `blackcliffpole`
- [ ] 流月针 `crescentpike`
- [ ] 决斗之枪 `deathmatch`
- [ ] 匣里灭辰 `dragonsbane`
- [ ] 试作星镰 `prototypestarglitter`
- [ ] 宗室猎枪 `royalspear`
- [ ] 龙脊长枪 `dragonspinespear`
- [ ] 千岩长枪 `lithicspear`
- [ ] 喜多院十文字 `kitaincrossspear`
- [ ] 断浪长鳍 `wavebreakersfin`
- [ ] 贯月矢 `moonpiercer`
- [ ] 风信之锋 `missivewindspear`
- [ ] 峡湾长歌 `balladofthefjords`
- [ ] 公义的酬报 `rightfulreward`
- [ ] 勘探钻机 `prospectorsdrill`
- [ ] 沙中伟贤的对答 `dialoguesofthedesertsages`
- [ ] 虹的行迹 `footprintoftherainbow`
- [ ] 镇山之钉 `mountainbracingbolt`
- [ ] 且住亭御咄 `tamayurateinoohanashi`
- [ ] 掘金之锹 `prospectorsshovel`
- [ ] 圣祭者的辉杖 `sacrificersstaff`
- [ ] 寒息 `frostbreath`
- [ ] 戍望谣歌 `songofthevigil`

**弓**

- [ ] 黑岩战弓 `blackcliffwarbow`
- [ ] 钢轮弓 `compoundbow`
- [x] 西风猎弓 `favoniuswarbow`（2026-11-28；随雅珂达加入，复用西风系列被动，参与月感电队对照）
- [ ] 试作澹月 `prototypecrescent`
- [ ] 宗室长弓 `royalbow`
- [ ] 弓藏 `rust`
- [ ] 祭礼弓 `sacrificialbow`
- [ ] 苍翠猎弓 `theviridescenthunt`
- [ ] 暗巷猎手 `alleyhunter`
- [ ] 风花之颂 `windblumeode`
- [ ] 幽夜华尔兹 `mitternachtswaltz`
- [ ] 破魔之弓 `hamayumi`
- [ ] 掠食者 `predator`
- [ ] 曚云之月 `mouunsmoon`
- [ ] 落霞 `fadingtwilight`
- [ ] 竭泽 `endoftheline`
- [ ] 王下近侍 `kingssquire`
- [ ] 鹮穿之喙 `ibispiercer`
- [ ] 烈阳之嗣 `scionoftheblazingsun`
- [ ] 静谧之曲 `songofstillness`
- [ ] 测距规 `rangegauge`
- [ ] 筑云 `cloudforged`
- [ ] 碎链 `chainbreaker`
- [ ] 缀花之翎 `flowerwreathedfeathers`
- [ ] 冷寂迸音 `sequenceofsolitude`
- [ ] 罗网勾针 `snarehook`
- [ ] 虹蛇的雨弦 `rainbowserpentsrainbow`
- [ ] 霜雪誓约 `covenantoffrostandsnow`
- [ ] 悬黎千钧 `jadevista`
- [ ] 柔风游弦 `breezebornerefrain`

**法器**

- [ ] 黑岩绯玉 `blackcliffagate`
- [ ] 昭心 `eyeofperception`
- [ ] 万国诸海图谱 `mappamare`
- [ ] 宗室秘法录 `royalgrimoire`
- [ ] 匣里日月 `solarpearl`
- [ ] 忍冬之果 `frostbearer`
- [ ] 暗巷的酒与诗 `wineandsong`
- [ ] 嘟嘟可故事集 `dodocotales`
- [ ] 白辰之环 `hakushinring`
- [ ] 证誓之明瞳 `oathsworneye`
- [ ] 盈满之实 `fruitoffulfillment`
- [ ] 流浪的晚星 `wanderingevenstar`
- [ ] 纯水流华 `flowingpurity`
- [ ] 遗祀玉珑 `sacrificialjade`
- [ ] 无垠蔚蓝之歌 `balladoftheboundlessblue`
- [ ] 苍纹角杯 `ashgravendrinkinghorn`
- [ ] 木棉之环 `ringofyaxche`
- [ ] 乘浪的回旋 `waveridingwhirl`
- [ ] 乌髓孑灯 `blackmarrowlantern`
- [ ] 天光的纺琴 `etherlightspindlelute`
- [ ] 霜辰 `dawningfrost`
- [ ] 群王局戏 `clashofkings`
- [ ] 寸心余响 `echoesoftheheart`
- [ ] 凝雪沉心 `wintersheavyheart`

## P16：其余圣遗物（四、五星套装，gcsim 均已实现）

- [ ] 悠古的磐岩 `archaicpetra`（依赖 P10 的结晶晶片拾取）
- [ ] 染血的骑士道 `bloodstainedchivalry`
- [ ] 渡过烈火的贤人 `lavawalker`
- [ ] 被怜爱的少女 `maidenbeloved`
- [ ] 逆飞的流星 `retracingbolide`
- [x] 平息鸣雷的尊者 `thundersoother`（2026-12-02；随刻晴完成并参与激化队对照；二件套角色雷元素抗性未模拟（与 gcsim 一致），四件套命中时按敌人雷元素附着状态提供 35% 伤害加成）
- [ ] 流浪大地的乐团 `wandererstroupe`
- [ ] 苍白之火 `paleflame`
- [ ] 追忆之注连 `shimenawasreminiscence`
- [ ] 华馆梦醒形骸记 `huskofopulentdreams`
- [ ] 来歆余响 `echoesofanoffering`
- [ ] 辰砂往生录 `vermillionhereafter`
- [ ] 沙上楼阁史话 `desertpavilionchronicle`
- [ ] 长夜之誓 `longnightsoath`
- [ ] 风起之日 `adaycarvedfromrisingwinds`
- [ ] 炉火融炼之心 `heartofthefurnace`

## P17：低星武器与圣遗物（低优先级）

### 三星武器

**单手剑**

- [ ] 冷刃 `coolsteel`
- [ ] 暗铁剑 `darkironsword`
- [ ] 吃虎鱼刀 `filletblade`
- [ ] 黎明神剑 `harbingerofdawn`
- [ ] 飞天御剑 `skyridersword`
- [ ] 旅行剑 `travelershandysword`

**双手剑**

- [ ] 沐浴龙血的剑 `bloodtaintedgreatsword`
- [ ] 以理服人 `debateclub`
- [ ] 铁影阔剑 `ferrousshadow`
- [ ] 飞天大御剑 `skyridergreatsword`
- [ ] 白铁大剑 `whiteirongreatsword`

**长柄武器**

- [ ] 黑缨枪 `blacktassel`
- [ ] 钺矛 `halberd`
- [ ] 白缨枪 `whitetassel`

**弓**

- [ ] 信使 `messenger`
- [ ] 鸦羽弓 `ravenbow`
- [ ] 反曲弓 `recurvebow`
- [ ] 神射手之誓 `sharpshootersoath`
- [ ] 弹弓 `slingshot`

**法器**

- [ ] 翡玉法球 `emeraldorb`
- [ ] 魔导绪论 `magicguide`
- [ ] 异世界行记 `otherworldlystory`
- [ ] 甲级宝珏 `twinnephrite`

### 一、二星武器

- [ ] 一、二星武器（没有被动，只需注册）：银剑 `silversword`、佣兵重剑 `oldmercspal`、铁尖枪 `ironpoint`、历练的猎弓 `seasonedhuntersbow`、口袋魔导书 `pocketgrimoire`、无锋剑 `dullblade`、训练大剑 `wastergreatsword`、新手长枪 `beginnersprotector`、猎弓 `huntersbow`、学徒笔记 `apprenticesnotes`

### 三、四星圣遗物

- [ ] 冒险家 `adventurer`（gcsim 未实现）
- [ ] 战狂 `berserker`
- [ ] 勇士之心 `braveheart`
- [ ] 守护之心 `defenderswill`
- [ ] 赌徒 `gambler`
- [ ] 教官 `instructor`
- [ ] 幸运儿 `luckydog`（gcsim 未实现）
- [ ] 武人 `martialartist`
- [ ] 祭水之人 `prayersfordestiny`（gcsim 未实现）
- [ ] 祭火之人 `prayersforillumination`（gcsim 未实现）
- [ ] 祭雷之人 `prayersforwisdom`（gcsim 未实现）
- [ ] 祭冰之人 `prayerstospringtime`（gcsim 未实现）
- [ ] 行者之心 `resolutionofsojourner`
- [ ] 学士 `scholar`
- [ ] 流放者 `theexile`
- [ ] 奇迹 `tinymiracle`（gcsim 未实现）
- [ ] 游医 `travelingdoctor`（gcsim 未实现）

## P18：7.2 版本新内容（至冬，gcsim 未实现）

- [x] 更新本地数据到 7.2（`python scripts/update_game_data.py --skip-enka`；2026-11-25：genshin-db `8e5badd`，已有角色、武器数值无变化，测试全部通过）
- [x] 尼可 `nicole`（火，魔导·秘仪辅助）（2026-11-28；与 gcsim 对照 `examples/gcsim/nicole_team.json`（法尔伽 / 砂糖 / 班尼特 / 尼可）0、1、2、4、6 命总伤均 +0.00%、全员一致；`examples/gcsim/nicole_international_team.json`（达达利亚 / 香菱 / 尼可 / 万叶）0、2、6 命 +0.29% / +0.21% / +0.04%，达达利亚、香菱、尼可一致，万叶差异来自同帧附着先后；`examples/gcsim/nicole_bloom_team.json`（白术 / 夜兰 / 班尼特 / 尼可，草原核爆炸召唤奥迹造影）0、1、2、6 命 +0.00%；引擎新增 `party_switch` 切人钩子、追加攻击可记在其他队员名下（帧数据按来源角色查找）；场上角色的剧变反应伤害经 `on_reaction_damage` 触发奥迹造影、突破四与 1 命）
- [x] 行秋雨帘剑环绕改为 0 伤害的水元素命中（2026-11-28；与 gcsim 一致，可触发命中类效果：`examples/gcsim/nicole_xingqiu_bloom_team.json` −23.6% → 0.00%，国家队 +3.2% → +2.3%，雷电国家队单种子 −1.4% → −0.8%，其余含行秋的对照队伍不变）
- [ ] 米提亚 `mitya`（雷，五星法器；需按本地数据自行核对）
- [ ] 瓦列里 `valeriy`（雷，四星单手剑；需按本地数据自行核对）
- [ ] 秘星典谕 `starsealededict`（五星法器，米提亚专武待确认）

## 远期（需要较大的引擎改动）

- [ ] 多目标与范围传播（多个敌人、扩散传播到其他目标）
- [x] 护盾系统（2026-11-28；`battle/shields.py`，对应 gcsim `pkg/core/player/shield`：护盾登记与按 key 覆盖、保护当前场上角色或指定角色、带 `incoming_damage` 的受击按元素倍率与护盾强效吸收、击破与到期发出 `ShieldEndEvent`；结晶护盾的元素精通加成作为护盾自身的护盾强效；接入尼可、茜特菈莉、钟离（坚璧、六命治疗、击破后减抗结束）、白术（击破时治疗与灵气脉）、伊涅芙、哥伦比娅（雨海护盾只保护自身）；34 个 gcsim 对照配置的本项目结果不变）
- [x] 塔利雅 `dahlia`（护盾为核心）（2026-11-28；西风之眷与圣眷护盾、祝颂计数与护盾重新唤出、突破一冻结、突破四攻速与 1/2/4/6 命；与 gcsim 对照 `examples/gcsim/dahlia_freeze_team.json`（神里绫华 / 申鹤 / 万叶 / 塔利雅）6 命 +0.39%、0 与 2 命 +0.74%，塔利雅、申鹤、万叶一致，绫华差异来自原有的冰华偏差与 gcsim 不加速连段首段普攻；6 命复苏不模拟）
- [x] 蓝砚 `lanyan`（护盾为核心）（2026-11-28；凤缕护盾与突破一元素转化、翦月环（腾跃时的普攻或战技键位，不推进普攻段数：引擎新增 `BattleAdapter.uncounted_keys`）、突破四按施放时元素精通、1/2/4/6 命；二命读取护盾剩余量用新增的 `ctx.shield(key)`；与 gcsim 对照 `examples/gcsim/lanyan_national_team.json`（香菱 / 班尼特 5 命 / 行秋 / 蓝砚）0、1、2 命 +0.15%、4、6 命 +0.36%，蓝砚、香菱、班尼特逐段一致，护盾生成帧、元素与吸收量一致；行秋差异为同帧二命减抗与剑雨锁面板（原有）；班尼特 6 命时 gcsim 把火伤加成给法器角色，转化后的翦月环火元素段 +13%（已知差异）；长按瞄准、突进未接触不支持）
- [ ] 奈芙尔 `nefer`（月绽放主 C；gcsim 未实现，需按本地数据自行核对）
- [ ] 莉奈娅 `linnea`、洛恩 `lohen`（gcsim 未实现，需按本地数据自行核对）
- [ ] 旅行者 `aether` / `lumine`（风、岩、雷、草、水、火、冰七种元素形态；本地数据缺少旅行者天赋文件，gcsim 已实现）
- [ ] 奇偶·男性 `manekin` / 奇偶·女性 `manekina`（gcsim 未实现）
