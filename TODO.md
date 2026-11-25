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

- [ ] 可选 gcsim 同帧结算顺序模式（敌人 / 道具 → 各角色任务队列 → 核心任务队列 → 新动作，同队列按入队先后），只用于对照，不改变默认结果；含 gcsim 的「未反应命中在帧末才附着元素」（见 BATTLE.md 已知差异）
- [ ] 可选「施放时锁定属性」模式，与 gcsim 入队时锁面板一致，用于对照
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
- [ ] 克洛琳德 `clorinde`（雷，生命之契，沿用阿蕾奇诺已有的生命之契）
- [ ] 八重神子 `yaemiko`（雷，杀生樱后台协同）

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
- [ ] 克洛琳德激化与 gcsim 对照
- [ ] 八重激化与 gcsim 对照

## P10：纳塔第二批与燃烧 / 结晶队（可与 gcsim 对照）

补上燃烧和结晶晶片的实际用法（引擎已有燃烧层与晶片输出，但没有角色依赖它们）。

对照队伍：恰斯卡队（恰斯卡 / 欧洛伦 / 班尼特 / 茜特菈莉）、娜维娅队（娜维娅 / 香菱 / 班尼特 / 钟离）、燃烧队（基尼奇 / 艾梅莉埃 / 希诺宁 / 班尼特）。

### 角色

- [ ] 恰斯卡 `chasca`（风，纳塔，夜魂；按队伍元素转化弹药）
- [ ] 欧洛伦 `ororon`（雷，纳塔，夜魂迸发后协同）
- [ ] 娜维娅 `navia`（岩，碎晶层数来自结晶晶片）
- [ ] 基尼奇 `kinich`（草，纳塔，夜魂）
- [ ] 艾梅莉埃 `emilie`（草，依赖燃烧状态）

### 武器

- [ ] 裁断 `verdict`（娜维娅）
- [ ] 山王长牙 `fangofthemountainking`（基尼奇）
- [ ] 柔灯挽歌 `lumidouceelegy`（艾梅莉埃）

### 圣遗物

- [ ] 回声之林夜话 `nighttimewhispersintheechoingwoods`
- [ ] 未竟的遐思 `unfinishedreverie`

### 引擎能力

- [ ] 结晶晶片拾取：晶片生成后按 gcsim 的拾取规则计入当前场上角色，并发出拾取事件（娜维娅碎晶、裁断约印、回声之林夜话使用）

### gcsim 对照

- [ ] 恰斯卡队与 gcsim 对照
- [ ] 娜维娅队与 gcsim 对照
- [ ] 燃烧队与 gcsim 对照

## P11：挪德卡莱第二批（月结晶 / 星反应，可与 gcsim 对照）

月结晶目前只有哥伦比娅能开启；星超导、星扩散还没有专门的雷、风输出角色。下列角色 gcsim 都已实现。

对照队伍：月结晶队（兹白 / 叶洛亚 / 哥伦比娅 / 芙宁娜）、月感电队换风位（菲林斯 / 伊涅芙 / 哥伦比娅 / 雅珂达）、星反应队（阿罗夏 / 布伦妮 / 奥黛塔 / 沃雅妮莎）。

### 角色

- [ ] 兹白 `zibai`（岩，开启月结晶，月结晶主 C）
- [ ] 叶洛亚 `illuga`（岩，月兆辅助，强化月结晶）
- [ ] 雅珂达 `jahoda`（风，月兆辅助）
- [ ] 阿罗夏 `alyosha`（雷，星超导）
- [ ] 布伦妮 `prune`（风，星扩散）

### 武器

- [ ] 朏魄含光 `lightbearingmoonshard`（兹白）

### gcsim 对照

- [ ] 月结晶队与 gcsim 对照
- [ ] 月感电队（雅珂达）与 gcsim 对照
- [ ] 星反应队与 gcsim 对照

## 远期（需要较大的引擎改动）

- [ ] 多目标与范围传播（多个敌人、扩散传播到其他目标）
- [ ] 护盾系统（护盾强效、吸收量；可接入钟离、坚定之岩的护盾下增伤与减抗、结晶护盾）
  - 之后再做以护盾为核心的角色：尼可 `nicole`、塔利雅 `dahlia`、蓝砚 `lanyan`（gcsim 已实现）
- [ ] 奈芙尔 `nefer`（月绽放主 C；gcsim 未实现，需按本地数据自行核对）
- [ ] 莉奈娅 `linnea`、洛恩 `lohen`（gcsim 未实现，需按本地数据自行核对）
