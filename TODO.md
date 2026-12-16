# 新增内容清单

以现有队伍（丝柯克 / 爱可菲 / 芙宁娜 / 沃雅妮莎）为核心挑选，按优先级排列。每完成一项，把 `[ ]` 改成 `[x]`，并在行尾写上完成日期；条目只保留名称、键与日期，不写实现说明（实现见代码与提交记录，与 gcsim 的对照结论写进 [GCSIM.md](GCSIM.md)）。

**“完成”的标准**（按 [EXTENDING.md](EXTENDING.md) 的验收清单）：已在 `extensions/builtins.py` 注册，`validation.py` 不再有 TODO，测试通过，机制文档已重新生成（`scripts/generate_mechanism_docs.py`）；角色还要在自己包的 `timings.json` 补齐帧数据，能用于按帧战斗。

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

- [x] 按帧战斗自动产生「夜魂迸发」（队伍有纳塔角色时，元素伤害触发，18/12/9 秒冷却）（2026-11-20）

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

- [x] 丝柯克队与 gcsim 对照（相同配装、手法，比较各角色伤害与能量），记录并修复差异（2026-11-21）
- [x] 永冻队与 gcsim 对照（2026-11-21）
- [x] 国家队与 gcsim 对照（2026-11-21）
- [x] 法尔伽队（法尔伽 / 砂糖 / 班尼特 / 夜兰）与 gcsim 对照（2026-11-21）
- [x] 星烁队（奥黛塔 / 桑多涅 / 万叶 / 茜特菈莉）与 gcsim 对照（2026-11-21）
- [x] 其余四队全员 6 命与 gcsim 对照（2026-11-21）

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

- [x] 按队伍中角色自动推导月兆等级、月兆成员和开启的月反应（2026-11-22）
- [x] 哥伦比娅突破四「新月自己的法则」：月之领域中雷暴云 33% 额外雷击、月绽放产生山月草露（18 秒至多 3 枚）、月笼 33% 额外攻击（2026-11-21）

### gcsim 对照

- [x] 月感电队（菲林斯 / 伊涅芙 / 哥伦比娅 / 砂糖；爱诺缺少已实现的大剑）与 gcsim 对照（2026-11-21）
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

- [ ] 可选 gcsim 同帧结算顺序模式（敌人 / 道具 → 各角色任务队列 → 核心任务队列 → 新动作，同队列按入队先后），只用于对照，不改变默认结果；含 gcsim 的「未反应命中在帧末才附着元素」（见 [GCSIM.md](GCSIM.md) 已知差异）
- [ ] gcsim 同帧内反应立即结算、未反应的附着（空附着或同元素补充）延到帧末：引擎目前立即附着，同帧先附着的元素会被后一段反应掉（万叶流风秋野已在角色内按此排定两段先后）
- [ ] gcsim 的元素附着冷却在 `ICDGroupResetTimer - 1`（标准 149 帧）后重置计数，同帧时重置任务与攻击按入队先后执行（雷电恶曜之眼：重置在前；申鹤领域跳伤：攻击在前）；引擎目前按 150 帧重置。改为 149 帧后辛焱边界变体中雷电、优菈逐段一致（发现于 2026-12-09）
- [x] 快照帧改为时间轴数据（2026-12-02）
- [ ] 纳西妲灭净三业在 `dori_lisa_aggravate_team` 的第 9 次比 gcsim 晚 6 帧（1197 vs 1191）：伤害相同，但改变了与菲谢尔挂雷的先后，按附着判定的增益会差（魔导绪论对照丽莎 −0.30%，发现于 2026-12-16）
- [ ] 可选 gcsim 式 `wait` 语义（从上一动作最早可取消帧开始计时）
- [ ] 沃雅妮莎仍标为暂定的动画 / 命中帧，从 gcsim 或 KQM 查实后替换（产球已按 ellen.wiki 补上，2026-12-09）
- [x] 班尼特二段蓄力与四命追击（2026-11-24）
- [x] 草原核生成延迟 30 帧、超绽放伤害延迟 60 帧、烈绽放与爆炸延迟 1 帧、生成后 300 帧到期，按 gcsim 统一（2026-11-24）

## P7：复用现有角色的热门队（可与 gcsim 对照）

每队只需新增一两名角色，其余队友已实现。gcsim 都已实现。

对照队伍：纳塔火队（玛薇卡 / 希诺宁 / 茜特菈莉 / 班尼特）、胡桃双水（胡桃 / 夜兰 / 行秋 / 钟离）、那维莱特队（那维莱特 / 芙宁娜 / 万叶 / 希诺宁）、甘雨永冻（甘雨 / 申鹤 / 万叶 / 心海）。

### 角色

- [x] 玛薇卡 `mavuika`（火，战意与夜魂；可检验自动夜魂迸发）
- [x] 希诺宁 `xilonen`（岩，减抗通用辅助，纳塔）
- [x] 胡桃 `hutao`（火，需要角色自身扣血）
- [x] 钟离 `zhongli`（岩，只做减抗与伤害；2026-11-28）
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

- [x] 玛拉妮 `mualani`（水，纳塔，夜魂；鲨鲨撕咬蒸发主 C；2026-11-24）
- [x] 夏沃蕾 `chevreuse`（火，超载队减抗与攻击加成；2026-11-24）
- [x] 菲谢尔 `fischl`（雷，后台奥兹协同；2026-11-24）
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

- [x] 生命之契：获得、清除（受治疗抵消）、按生命之契数值增伤与触发装备（2026-11-24）

### gcsim 对照

- [x] 玛拉妮蒸发与 gcsim 对照（2026-11-24）
- [x] 超载队与 gcsim 对照（2026-11-24）
- [x] 激化队与 gcsim 对照（2026-11-24）
- [x] 阿蕾奇诺蒸发与 gcsim 对照（2026-11-24）

## P9：复用现有角色的热门队（第三批，可与 gcsim 对照）

每队只需新增一名角色，其余队友已实现。gcsim 都已实现。

对照队伍：国际（达达利亚 / 香菱 / 班尼特 / 万叶）、莱欧斯利冻结（莱欧斯利 / 芙宁娜 / 万叶 / 申鹤）、克洛琳德激化（克洛琳德 / 菲谢尔 / 纳西妲 / 白术）、八重激化（八重神子 / 菲谢尔 / 纳西妲 / 万叶）。

### 角色

- [x] 达达利亚 `tartaglia`（水，断流标记与近战形态；单目标下只模拟一个断流目标；2026-11-24）
- [x] 莱欧斯利 `wriothesley`（冰，战技期间自身扣血强化普攻，沿用已有的角色自身扣血；2026-11-25）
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

- [x] 国际队与 gcsim 对照（2026-11-25）
- [x] 莱欧斯利冻结与 gcsim 对照（2026-11-25）
- [x] 克洛琳德激化与 gcsim 对照（2026-11-25）
- [x] 八重激化与 gcsim 对照（2026-11-25）
- [x] 八重神子「启示」变体（`revelation: true`；2026-12-02）
- [x] 莱欧斯利「启示」变体（`revelation: true`；2026-12-02）

## P10：纳塔第二批与燃烧 / 结晶队（可与 gcsim 对照）

补上燃烧和结晶晶片的实际用法（引擎已有燃烧层与晶片输出，但没有角色依赖它们）。

对照队伍：恰斯卡队（恰斯卡 / 欧洛伦 / 班尼特 / 茜特菈莉）、娜维娅队（娜维娅 / 香菱 / 班尼特 / 钟离）、燃烧队（基尼奇 / 艾梅莉埃 / 希诺宁 / 班尼特）。

### 角色

- [x] 恰斯卡 `chasca`（风，纳塔，夜魂；按队伍元素转化弹药；2026-11-25）
- [x] 欧洛伦 `ororon`（雷，纳塔，夜魂迸发后协同；2026-11-25）
- [x] 娜维娅 `navia`（岩，碎晶层数来自结晶晶片）（2026-11-25）
- [x] 基尼奇 `kinich`（草，纳塔，夜魂）（2026-11-25）
- [x] 艾梅莉埃 `emilie`（草，依赖燃烧状态）（2026-11-27）

### 武器

- [x] 裁断 `verdict`（娜维娅）（2026-11-27）
- [x] 山王长牙 `fangofthemountainking`（基尼奇）（2026-11-27）
- [x] 柔灯挽歌 `lumidouceelegy`（艾梅莉埃）（2026-11-27）

### 圣遗物

- [x] 回声之林夜话 `nighttimewhispersintheechoingwoods`（2026-11-27）
- [x] 未竟的遐思 `unfinishedreverie`（2026-11-27）

### 引擎能力

- [x] 结晶晶片拾取：晶片生成后按 gcsim 的拾取规则计入当前场上角色，并发出拾取事件（娜维娅碎晶、裁断约印、回声之林夜话使用）（2026-11-25）

### gcsim 对照

- [x] 恰斯卡队与 gcsim 对照（2026-11-27）
- [x] 娜维娅队与 gcsim 对照（2026-11-27）
- [x] 燃烧队与 gcsim 对照（2026-11-27）

## P11：挪德卡莱第二批（月结晶 / 星反应，可与 gcsim 对照）

月结晶目前只有哥伦比娅能开启；星超导、星扩散还没有专门的雷、风输出角色。下列角色 gcsim 都已实现。

对照队伍：月结晶队（兹白 / 叶洛亚 / 哥伦比娅 / 芙宁娜）、月感电队换风位（菲林斯 / 伊涅芙 / 哥伦比娅 / 雅珂达）、星反应队（阿罗夏 / 布伦妮 / 奥黛塔 / 沃雅妮莎）。

### 角色

- [x] 兹白 `zibai`（岩，开启月结晶，月结晶主 C）（2026-11-28）
- [x] 叶洛亚 `illuga`（岩，月兆辅助，强化月结晶）（2026-11-28）
- [x] 雅珂达 `jahoda`（风，月兆辅助）（2026-11-28）
- [x] 阿罗夏 `alyosha`（雷，星超导）（2026-12-01）
- [x] 布伦妮 `prune`（风，星扩散）（2026-12-01）

### 武器

- [x] 朏魄含光 `lightbearingmoonshard`（兹白）（2026-12-01）

### gcsim 对照

- [x] 月结晶队与 gcsim 对照（2026-12-01）
- [x] 月感电队（雅珂达）与 gcsim 对照（2026-11-28）
- [x] 星反应队与 gcsim 对照（2026-12-01）

## P12：其余五星角色（gcsim 均已实现）

每完成一名角色，挑一支队友都已实现的常见队伍与 gcsim 对照，并在 [GCSIM.md](GCSIM.md) 的对照表中补一行。专武列在 P14。

### 蒙德 / 璃月

- [x] 琴 `jean`（风）（2026-12-02）
- [x] 迪卢克 `diluc`（火）（2026-12-02）
- [x] 刻晴 `keqing`（雷）（2026-12-02）
- [x] 可莉 `klee`（火）（2026-12-02）
- [x] 莫娜 `mona`（水）（2026-12-02）
- [x] 七七 `qiqi`（冰）（2026-12-02）
- [x] 七七「启示」变体（`revelation: true`；2026-12-02）
- [x] 温迪 `venti`（风；单目标下聚怪不模拟）（2026-12-02）
- [x] 阿贝多 `albedo`（岩）（2026-12-03）
- [x] 魈 `xiao`（风）（2026-12-03）
- [x] 优菈 `eula`（冰，物理）（2026-12-03）

### 稻妻

- [x] 宵宫 `yoimiya`（火）（2026-12-03）
- [x] 埃洛伊 `aloy`（冰）（2026-12-03）
- [x] 荒泷一斗 `aratakiitto`（岩）（2026-12-03）
- [x] 神里绫人 `kamisatoayato`（水）（2026-12-03）
- [x] 梦见月瑞希 `yumemizukimizuki`（风）（2026-12-03）

### 须弥

- [x] 提纳里 `tighnari`（草）（2026-12-03）
- [x] 赛诺 `cyno`（雷）（2026-12-04）
- [x] 流浪者 `wanderer`（风）（2026-12-04）
- [x] 迪希雅 `dehya`（火）（2026-12-04）

### 枫丹

- [x] 林尼 `lyney`（火）（2026-12-04）
- [x] 闲云 `xianyun`（风）（2026-12-04）
- [x] 千织 `chiori`（岩）（2026-12-04）
- [x] 希格雯 `sigewinne`（水）（2026-12-04）

### 纳塔 / 挪德卡莱

- [x] 瓦雷莎 `varesa`（雷，纳塔，夜魂）（2026-12-04）
- [x] 杜林 `durin`（火）（2026-12-04）

## P13：其余四星角色（除卡齐娜外 gcsim 均已实现）

护盾系统已接入（2026-11-28）：标“护盾”的角色按 EXTENDING.md 的护盾一行发出 `ShieldEvent`（元素、基础吸收量、持续时间），按帧战斗即可吸收伤害、被击破并发出 `ShieldEndEvent`。

### 蒙德

- [x] 安柏 `amber`（火）（2026-12-04）
- [x] 芭芭拉 `barbara`（水）（2026-12-04）
- [x] 凯亚 `kaeya`（冰）（2026-12-07）
- [x] 丽莎 `lisa`（雷）（2026-12-07）
- [x] 诺艾尔 `noelle`（岩，护盾）（2026-12-07）
- [x] 雷泽 `razor`（雷）（2026-12-07）
- [x] 迪奥娜 `diona`（冰，护盾）（2026-12-07）
- [x] 罗莎莉亚 `rosaria`（冰）（2026-12-07）
- [x] 米卡 `mika`（冰）（2026-12-07）

### 璃月

- [x] 北斗 `beidou`（雷，护盾）（2026-12-09）
- [x] 重云 `chongyun`（冰）（2026-12-09）
- [x] 凝光 `ningguang`（岩）（2026-12-09）
- [x] 辛焱 `xinyan`（火，护盾）（2026-12-09）
- [x] 烟绯 `yanfei`（火）（2026-12-09）
- [x] 云堇 `yunjin`（岩）（2026-12-09）
- [x] 瑶瑶 `yaoyao`（草）（2026-12-09）
- [x] 嘉明 `gaming`（火）（2026-12-09）

### 稻妻

- [x] 早柚 `sayu`（风）（2026-12-12）
- [x] 九条裟罗 `kujousara`（雷）（2026-12-12）
- [x] 托马 `thoma`（火，护盾）（2026-12-12）
- [x] 五郎 `gorou`（岩）（2026-12-12）
- [x] 鹿野院平藏 `shikanoinheizou`（风）（2026-12-12）
- [x] 绮良良 `kirara`（草，护盾）（2026-12-12）

### 须弥

- [x] 柯莱 `collei`（草）（2026-12-12）
- [x] 多莉 `dori`（雷）（2026-12-12）
- [x] 坎蒂丝 `candace`（水）（2026-12-12）
- [x] 莱依拉 `layla`（冰，护盾）（2026-12-13）
- [x] 珐露珊 `faruzan`（风）（2026-12-13）
- [x] 卡维 `kaveh`（草）（2026-12-12）
- [x] 赛索斯 `sethos`（雷）（2026-12-13）

### 枫丹

- [x] 菲米尼 `freminet`（冰）（2026-12-12）
- [x] 琳妮特 `lynette`（风）（2026-12-12）
- [x] 夏洛蒂 `charlotte`（冰）（2026-12-12）

### 纳塔

- [x] 卡齐娜 `kachina`（gcsim 未实现）（2026-12-09）
- [x] 伊安珊 `iansan`（雷，夜魂）（2026-12-12）
- [x] 伊法 `ifa`（风，夜魂）（2026-12-12）

## P14：其余五星武器（gcsim 均已实现）

括号内是对应角色（专武）。

**单手剑**

- [x] 风鹰剑 `aquilafavonia`（2026-12-07）
- [x] 斫峰之刃 `summitshaper`（2026-12-07）
- [x] 磐岩结绿 `primordialjadecutter`（2026-12-07）
- [x] 波乱月白经津 `harangeppakufutsu`（神里绫人）（2026-12-07）
- [x] 有乐御簾切 `urakumisugiri`（千织）（2026-12-07）
- [x] 黑蚀 `athameartis`（杜林）（2026-12-07）
- [x] 星锋剑 `exaiphanesblade`（2026-12-07）
- [x] 白湖冬羽 `whitelakefrostfeather`（2026-12-07）

**双手剑**

- [x] 天空之傲 `skywardpride`（2026-12-07）
- [x] 狼的末路 `wolfsgravestone`（2026-12-07）
- [x] 无工之剑 `theunforged`（护盾下效果翻倍；按帧战斗用护盾系统判定，显式接口用 `shielded`）（2026-12-07）
- [x] 松籁响起之时 `songofbrokenpines`（优菈）（2026-12-07）
- [x] 赤角石溃杵 `redhornstonethresher`（荒泷一斗）（2026-12-07）
- [x] 苇海信标 `beaconofthereedsea`（迪希雅）（2026-12-07）
- [x] 狼的武功歌 `gestofthemightywolf`（2026-12-07）

**长柄武器**

- [x] 和璞鸢 `primordialjadewingedspear`（魈）（2026-12-07）
- [x] 天空之脊 `skywardspine`（2026-12-07）
- [x] 贯虹之槊 `vortexvanquisher`（护盾下效果翻倍；按帧战斗用护盾系统判定，显式接口用 `shielded`）（2026-12-07）
- [x] 赤沙之杖 `staffofthescarletsands`（赛诺）（2026-12-07）
- [x] 灾悔 `disasterandremorse`（2026-12-07）

**弓**

- [x] 天空之翼 `skywardharp`（2026-12-07）
- [x] 终末嗟叹之诗 `elegyfortheend`（温迪）（2026-12-07）
- [x] 冬极白星 `polarstar`（达达利亚）（2026-12-07）
- [x] 猎人之径 `hunterspath`（提纳里）（2026-12-07）
- [x] 最初的大魔术 `thefirstgreatmagic`（林尼）（2026-12-07）
- [x] 白雨心弦 `silvershowerheartstrings`（希格雯）（2026-12-07）
- [x] 黎明破晓之史 `thedaybreakchronicles`（2026-12-07）
- [x] 霜结的誓金枝 `goldenfrostboundoath`（2026-12-07）

**法器**

- [x] 四风原典 `lostprayertothesacredwinds`（2026-12-07）
- [x] 天空之卷 `skywardatlas`（2026-12-07）
- [x] 尘世之锁 `memoryofdust`（护盾下效果翻倍；按帧战斗用护盾系统判定，显式接口用 `shielded`）（2026-12-07）
- [x] 图莱杜拉的回忆 `tulaytullahsremembrance`（流浪者）（2026-12-07）
- [x] 碧落之珑 `jadefallssplendor`（白术）（2026-12-07）
- [x] 鹤鸣余音 `cranesechoingcall`（闲云）（2026-12-07）
- [x] 溢彩心念 `vividnotions`（梦见月瑞希）（2026-12-07）
- [x] 真语秘匣 `reliquaryoftruth`（奈芙尔）（2026-12-07）
- [x] 尘光七谕 `angelosheptades`（2026-12-07）

## P15：其余四星武器（除特别注明外 gcsim 均已实现）

**单手剑**

- [x] 黑岩长剑 `blackclifflongsword`（2026-12-14）
- [x] 匣里龙吟 `lionsroar`（2026-12-14）
- [x] 试作斩岩 `prototyperancour`（2026-12-14）
- [x] 宗室长剑 `royallongsword`（2026-12-14）
- [x] 降临之剑 `swordofdescension`（2026-12-14）
- [x] 黑剑 `theblacksword`（2026-12-14）
- [x] 笛剑 `theflute`（2026-12-14）
- [x] 腐殖之剑 `festeringdesire`（2026-12-14）
- [x] 暗巷闪光 `thealleyflash`（2026-12-14）
- [x] 天目影打刀 `amenomakageuchi`（2026-12-14）
- [x] 辰砂之纺锤 `cinnabarspindle`（2026-12-14）
- [x] 笼钓瓶一心 `kagotsurubeisshin`（2026-12-14）
- [x] 「一心传」名刀 `prizedisshinblade`（三种形态 `prizedisshinblade-01/-02`；gcsim 未实现）（2026-12-14）
- [x] 原木刀 `sapwoodblade`（2026-12-14）
- [x] 西福斯的月光 `xiphosmoonlight`（2026-12-14）
- [x] 东花坊时雨 `toukaboushigure`（2026-12-14）
- [x] 海渊终曲 `finaleofthedeep`（2026-12-14）
- [x] 船坞长剑 `thedockhandsassistant`（2026-12-14）
- [x] 水仙十字之剑 `swordofnarzissenkreuz`（2026-12-14）
- [x] 息燧之笛 `fluteofezpitzal`（2026-12-14）
- [x] 弥坚骨 `sturdybone`（2026-12-14）
- [x] 厄水之祸 `calamityofeshu`（2026-12-14）
- [x] 织月者的曙色 `moonweaversdawn`（2026-12-14）
- [x] 谧音吹哨 `serenityscall`（2026-12-14）
- [x] 引火之源 `emberwell`（2026-12-14）
- [x] 熔猎异端之刃 `hereticsmoltenblade`（2026-12-14）
- [x] 新枝 `newbough`（2026-12-14）
- [x] 银釭 `silverlight`（2026-12-14）

**双手剑**

- [x] 黑岩斩刀 `blackcliffslasher`（2026-12-14）
- [x] 西风大剑 `favoniusgreatsword`（2026-12-14）
- [x] 试作古华 `prototypearchaic`（2026-12-15）
- [x] 雨裁 `rainslasher`（2026-12-15）
- [x] 宗室大剑 `royalgreatsword`（2026-12-15）
- [x] 祭礼大剑 `sacrificialgreatsword`（2026-12-15）
- [x] 螭骨剑 `serpentspine`（2026-12-15）
- [x] 钟剑 `thebell`（2026-12-15）
- [x] 白影剑 `whiteblind`（2026-12-15）
- [x] 雪葬的星银 `snowtombedstarsilver`（2026-12-15）
- [x] 千岩古剑 `lithicblade`（2026-12-15）
- [x] 桂木斩长正 `katsuragikirinagamasa`（2026-12-15）
- [x] 衔珠海皇 `luxurioussealord`（2026-12-15）
- [x] 恶王丸 `akuoumaru`（2026-12-15）
- [x] 森林王器 `forestregalia`（2026-12-15）
- [x] 玛海菈的水色 `makhairaaquamarine`（2026-12-15）
- [x] 饰铁之花 `mailedflower`（2026-12-15）
- [x] 聊聊棒 `talkingstick`（2026-12-15）
- [x] 浪影阔剑 `tidalshadow`（2026-12-15）
- [x] 便携动力锯 `portablepowersaw`（2026-12-15）
- [x] 「究极霸王超级魔剑」 `ultimateoverlordsmegamagicsword`（2026-12-15）
- [x] 撼地者 `earthshaker`（2026-12-15）
- [x] 硕果钩 `fruitfulhook`（2026-12-15）
- [x] 拾慧铸熔 `flameforgedinsight`（2026-12-15）
- [x] 万能钥匙 `masterkey`（2026-12-15）
- [x] 救赎之斩 `bladeofatonement`（2026-12-15）
- [x] 金律铸影 `forgedbythegoldenmelody`（2026-12-15）

**长柄武器**

- [x] 黑岩刺枪 `blackcliffpole`（2026-12-15）
- [x] 流月针 `crescentpike`（2026-12-15）
- [x] 决斗之枪 `deathmatch`（2026-12-15）
- [x] 匣里灭辰 `dragonsbane`（2026-12-15）
- [x] 试作星镰 `prototypestarglitter`（2026-12-15）
- [x] 宗室猎枪 `royalspear`（2026-12-15）
- [x] 龙脊长枪 `dragonspinespear`（2026-12-15）
- [x] 千岩长枪 `lithicspear`（2026-12-15）
- [x] 喜多院十文字 `kitaincrossspear`（2026-12-15）
- [x] 断浪长鳍 `wavebreakersfin`（2026-12-15）
- [x] 贯月矢 `moonpiercer`（2026-12-15）
- [x] 风信之锋 `missivewindspear`（2026-12-15）
- [x] 峡湾长歌 `balladofthefjords`（2026-12-15）
- [x] 公义的酬报 `rightfulreward`（2026-12-15）
- [x] 勘探钻机 `prospectorsdrill`（2026-12-15）
- [x] 沙中伟贤的对答 `dialoguesofthedesertsages`（2026-12-15）
- [x] 虹的行迹 `footprintoftherainbow`（2026-12-15）
- [x] 镇山之钉 `mountainbracingbolt`（2026-12-15）
- [x] 且住亭御咄 `tamayurateinoohanashi`（2026-12-15）
- [x] 掘金之锹 `prospectorsshovel`（2026-12-15）
- [x] 圣祭者的辉杖 `sacrificersstaff`（2026-12-15）
- [x] 寒息 `frostbreath`（2026-12-15）
- [x] 戍望谣歌 `songofthevigil`（2026-12-15）

**弓**

- [x] 黑岩战弓 `blackcliffwarbow`（2026-12-15）
- [x] 钢轮弓 `compoundbow`（2026-12-15）
- [x] 西风猎弓 `favoniuswarbow`（2026-11-28）
- [x] 试作澹月 `prototypecrescent`（2026-12-15）
- [x] 宗室长弓 `royalbow`（2026-12-15）
- [x] 弓藏 `rust`（2026-12-15）
- [x] 祭礼弓 `sacrificialbow`（2026-12-15）
- [x] 苍翠猎弓 `theviridescenthunt`（2026-12-15）
- [x] 暗巷猎手 `alleyhunter`（2026-12-15）
- [x] 风花之颂 `windblumeode`（2026-12-15）
- [x] 幽夜华尔兹 `mitternachtswaltz`（2026-12-15）
- [x] 破魔之弓 `hamayumi`（2026-12-15）
- [x] 掠食者 `predator`（2026-12-15）
- [x] 曚云之月 `mouunsmoon`（2026-12-16）
- [x] 落霞 `fadingtwilight`（2026-12-16）
- [x] 竭泽 `endoftheline`（2026-12-16）
- [x] 王下近侍 `kingssquire`（2026-12-16）
- [x] 鹮穿之喙 `ibispiercer`（2026-12-16）
- [x] 烈阳之嗣 `scionoftheblazingsun`（2026-12-16）
- [x] 静谧之曲 `songofstillness`（2026-12-16）
- [x] 测距规 `rangegauge`（2026-12-16）
- [x] 筑云 `cloudforged`（2026-12-15）
- [x] 碎链 `chainbreaker`（2026-12-16）
- [x] 缀花之翎 `flowerwreathedfeathers`（2026-12-16）
- [x] 冷寂迸音 `sequenceofsolitude`（2026-12-16）
- [x] 罗网勾针 `snarehook`（2026-12-16）
- [x] 虹蛇的雨弦 `rainbowserpentsrainbow`（2026-12-16）
- [x] 霜雪誓约 `covenantoffrostandsnow`（2026-12-16）
- [x] 悬黎千钧 `jadevista`（2026-12-16）
- [x] 柔风游弦 `breezebornerefrain`（2026-12-16）

**法器**

- [x] 黑岩绯玉 `blackcliffagate`（2026-12-16）
- [x] 昭心 `eyeofperception`（2026-12-16）
- [x] 万国诸海图谱 `mappamare`（2026-12-16）
- [x] 宗室秘法录 `royalgrimoire`（2026-12-16）
- [x] 匣里日月 `solarpearl`（2026-12-16）
- [x] 忍冬之果 `frostbearer`（2026-12-16）
- [x] 暗巷的酒与诗 `wineandsong`（2026-12-16）
- [x] 嘟嘟可故事集 `dodocotales`（2026-12-16）
- [x] 白辰之环 `hakushinring`（2026-12-16）
- [x] 证誓之明瞳 `oathsworneye`（2026-12-16）
- [x] 盈满之实 `fruitoffulfillment`（2026-12-16）
- [x] 流浪的晚星 `wanderingevenstar`（2026-12-16）
- [x] 纯水流华 `flowingpurity`（2026-12-16）
- [x] 遗祀玉珑 `sacrificialjade`（2026-12-16）
- [x] 无垠蔚蓝之歌 `balladoftheboundlessblue`（2026-12-16）
- [x] 苍纹角杯 `ashgravendrinkinghorn`（2026-12-16）
- [x] 木棉之环 `ringofyaxche`（2026-12-16）
- [x] 乘浪的回旋 `waveridingwhirl`（2026-12-16）
- [x] 乌髓孑灯 `blackmarrowlantern`（2026-12-16）
- [x] 天光的纺琴 `etherlightspindlelute`（2026-12-16）
- [x] 霜辰 `dawningfrost`（2026-12-16）
- [x] 群王局戏 `clashofkings`（2026-12-16）
- [x] 寸心余响 `echoesoftheheart`（2026-12-16）
- [x] 凝雪沉心 `wintersheavyheart`（2026-12-16）

## P16：其余圣遗物（四、五星套装，gcsim 均已实现）

- [x] 悠古的磐岩 `archaicpetra`（2026-12-04）
- [x] 染血的骑士道 `bloodstainedchivalry`（2026-12-04）
- [x] 渡过烈火的贤人 `lavawalker`（2026-12-04）
- [x] 被怜爱的少女 `maidenbeloved`（2026-12-04）
- [x] 逆飞的流星 `retracingbolide`（2026-12-04）
- [x] 平息鸣雷的尊者 `thundersoother`（2026-12-02）
- [x] 流浪大地的乐团 `wandererstroupe`（2026-12-04）
- [x] 苍白之火 `paleflame`（2026-12-07）
- [x] 追忆之注连 `shimenawasreminiscence`（2026-12-07）
- [x] 华馆梦醒形骸记 `huskofopulentdreams`（2026-12-07）
- [x] 来歆余响 `echoesofanoffering`（2026-12-07）
- [x] 辰砂往生录 `vermillionhereafter`（2026-12-07）
- [x] 沙上楼阁史话 `desertpavilionchronicle`（2026-12-07）
- [x] 长夜之誓 `longnightsoath`（2026-12-07）
- [x] 风起之日 `adaycarvedfromrisingwinds`（2026-12-07）
- [x] 炉火融炼之心 `heartofthefurnace`（2026-12-07）

## P17：低星武器与圣遗物（低优先级）

### 三星武器

**单手剑**

- [x] 冷刃 `coolsteel`（2026-12-16）
- [x] 暗铁剑 `darkironsword`（2026-12-16）
- [x] 吃虎鱼刀 `filletblade`（2026-12-16）
- [x] 黎明神剑 `harbingerofdawn`（2026-12-16）
- [x] 飞天御剑 `skyridersword`（2026-12-16）
- [x] 旅行剑 `travelershandysword`（2026-12-16）

**双手剑**

- [x] 沐浴龙血的剑 `bloodtaintedgreatsword`（2026-12-16）
- [x] 以理服人 `debateclub`（2026-12-16）
- [x] 铁影阔剑 `ferrousshadow`（2026-12-16）
- [x] 飞天大御剑 `skyridergreatsword`（2026-12-16）
- [x] 白铁大剑 `whiteirongreatsword`（2026-12-16）

**长柄武器**

- [x] 黑缨枪 `blacktassel`（2026-12-16）
- [x] 钺矛 `halberd`（2026-12-16）
- [x] 白缨枪 `whitetassel`（2026-12-16）

**弓**

- [x] 信使 `messenger`（2026-12-16）
- [x] 鸦羽弓 `ravenbow`（2026-12-16）
- [x] 反曲弓 `recurvebow`（2026-12-16）
- [x] 神射手之誓 `sharpshootersoath`（2026-12-16）
- [x] 弹弓 `slingshot`（2026-12-16）

**法器**

- [x] 翡玉法球 `emeraldorb`（2026-12-16）
- [x] 魔导绪论 `magicguide`（2026-12-16）
- [x] 异世界行记 `otherworldlystory`（2026-12-16）
- [x] 甲级宝珏 `twinnephrite`（2026-12-16）

### 一、二星武器

- [x] 一、二星武器（没有被动，只需注册）：银剑 `silversword`、佣兵重剑 `oldmercspal`、铁尖枪 `ironpoint`、历练的猎弓 `seasonedhuntersbow`、口袋魔导书 `pocketgrimoire`、无锋剑 `dullblade`、训练大剑 `wastergreatsword`、新手长枪 `beginnersprotector`、猎弓 `huntersbow`、学徒笔记 `apprenticesnotes`（2026-12-16）

### 三、四星圣遗物

- [x] 冒险家 `adventurer`（gcsim 未实现）（2026-12-16）
- [x] 战狂 `berserker`（2026-12-16）
- [x] 勇士之心 `braveheart`（2026-12-16）
- [x] 守护之心 `defenderswill`（2026-12-16）
- [x] 赌徒 `gambler`（2026-12-16）
- [x] 教官 `instructor`（2026-12-10）
- [x] 幸运儿 `luckydog`（gcsim 未实现）（2026-12-16）
- [x] 武人 `martialartist`（2026-12-16）
- [x] 祭水之人 `prayersfordestiny`（gcsim 未实现，2026-12-16）
- [x] 祭火之人 `prayersforillumination`（gcsim 未实现，2026-12-16）
- [x] 祭雷之人 `prayersforwisdom`（gcsim 未实现，2026-12-16）
- [x] 祭冰之人 `prayerstospringtime`（gcsim 未实现，2026-12-16）
- [x] 行者之心 `resolutionofsojourner`（2026-12-16）
- [x] 学士 `scholar`（2026-12-16）
- [x] 流放者 `theexile`（2026-12-16）
- [x] 奇迹 `tinymiracle`（gcsim 未实现）（2026-12-16）
- [x] 游医 `travelingdoctor`（gcsim 未实现）（2026-12-16）

## P18：7.2 版本新内容（至冬，gcsim 未实现）

- [x] 更新本地数据到 7.2（`python scripts/update_game_data.py --skip-enka`；2026-11-25）
- [x] 尼可 `nicole`（火，魔导·秘仪辅助）（2026-11-28）
- [x] 行秋雨帘剑环绕改为 0 伤害的水元素命中（2026-11-28）
- [x] 米提亚 `mitya`（2026-12-09）
- [x] 瓦列里 `valeriy`（2026-12-09）
- [x] 秘星典谕 `starsealededict`（五星法器，米提亚专武）（2026-12-13）

## 远期（需要较大的引擎改动）

- [ ] 多目标与范围传播（多个敌人、扩散传播到其他目标）
- [x] 护盾系统（2026-11-28）
- [x] 塔利雅 `dahlia`（护盾为核心）（2026-11-28）
- [x] 蓝砚 `lanyan`（护盾为核心）（2026-11-28）
- [x] 奈芙尔 `nefer`（2026-12-09）
- [x] 莉奈娅 `linnea`（2026-12-09）
- [x] 洛恩 `lohen`（2026-12-09）
- [x] 旅行者 `aether` / `lumine`（风、岩、雷、草、水、火、冰七种元素形态）（2026-12-14）
