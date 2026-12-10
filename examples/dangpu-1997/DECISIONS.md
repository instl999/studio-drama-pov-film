# 开拍前要你定的事

脚本：script.txt，2 个画面，台词 20 句、约 149 字，照原稿一句不删大约 65 秒。

## 1. 真实人物的名字
工具不让真实公众人物的名字进提示词和文件。读稿后填：原文、建议的换法。
- 没有。剧本里没有真实公众人物。

## 2. 品牌和商标
画面里一律做成不带字、不带标的；台词里出现的照原稿说。查到：没有

## 3. 可能被平台拦的情节
查到：没有
每一处：照拍，还是换一种拍法。
- 当铺压价、死当：普通的生意场面，照拍。
- 钞票：画面里的钱一律对折，只露浅色纸边，不出图案和数字（避免可读文字和人民币图案）。

## 4. 数字和年份
1997年、2007年
哪些上屏，哪些只留在故事里。
- 上屏的只有两个日期行：「1997年冬」「2007年冬」。没有钱数上屏；三百、四百、五百、一百都是台词，不需要出处（facts 为空）。

## 5. 说话的人
姑娘、我、掌柜
主人公的台词由视频模型在片段里说出来；旁白只出字，不配音。

## 6. 只出字的旁白
只在画面自己说不清、或者能添一句冷幽默的地方留。拟好后列在这里。
- 不加。16:9 默认关旁白，画面已经把每一拍说清楚了。

## 7. 成片规格和积分上限
| 规格 | 做法 | 大约积分 |
|---|---|---|
| 720p+超分（默认） | 按 720p 生成，看过通过的镜头再用即梦快速超分到 1080p | 2080 |
| 720p | 直接按 720p 生成，合成时放大到 1080 | 2015 |
| 480p | 样片直接合成，放大到 1080 | 907 |
| 1080p | 先出样片，通过后逐条导出 | 5067 |
| 480p+超分 | 先出 480p 样片，看过通过的镜头再用即梦快速超分到 1080p | 972 |

按 55% 重做估的（2026-12 三部 16:9 试片实测的重拍比例）。不说就按 720p+超分；给一个积分上限，到上限就停下来问。
- 我建议 720p+超分（720p_up）。具体数以 `film.py budget` 为准（见下）。积分上限：等你给。

## 8. 画幅和音乐
默认横屏 16:9，配乐从你的音乐库按情绪挑（每段的情绪写在 film.json 的 music 里）；不要配乐就写 "music": false。每次合成都另出一版没有配乐的（.nomusic.mp4）。竖屏 9:16 也能做，说一声。
- 我选的情绪：S01 起 nostalgic（怀旧），S07（手帕打开）起 touching（感人）。

## 我要先看一眼的句子
下面这些是脚本里没用冒号写明、或者没写清谁说的；我读稿后定，不用你管，除非我在上面问到。
- 没有

## 我做的选择（一行一条）
- 片名「当铺小学徒」：剧本里没有片名，我起的。
- 主人公十年里一直在这家当铺，所以两场用同一个场景、同一个视角；只换人物造型、手和袖口。
- 玉镯做成道具参考图（跨十年要一模一样）。
- 主人公的声音：年轻男声，低，慢，有点木讷（两个年代同一句描述）。


## Plan changes after the 2026-12-10 check (all plan text; every spoken line word for word)

- The handkerchief bundle comes out of my own small drawer under the counter, not my coat's inner pocket (the script's △ line says 棉袄内兜). The pocket put my coat front and the sweater under it in frame, and my hand going to it in S06 hinted at the reveal before it landed.
- The boss stands up to glare in S03 and sits back down for S04, and I step back down off the 40 cm step in S08, level with her for the last frame. Seven of eight shots used to look down.
- Eye height is 1.65 m above the step I stand on, 40 cm above the floor outside. The boss shares the step: level when he stands, below when he sits; the girl outside is below.
- Sentences repeated word for word to reach the length floor are gone; S06 has new detail in their place.
- In S02 the boss says his lines to the girl at the window; that is why he never looks at me.
- In S08 she closes my fingers in one move, not one by one.
