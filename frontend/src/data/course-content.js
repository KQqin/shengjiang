export const courseNames = {
  1: '五四运动与新文化启蒙',
  4: '遵义会议：生死攸关转折点',
  7: '乡村振兴战略解读',
  10: '延安精神与党的优良作风',
  11: '革命年代青年榜样故事',
  12: '经济学本科学生党支部',
}

export const defaultGame = {
  title: '🎮 历史抉择',
  scenario: '1919 年 6 月，北洋政府逮捕大批学生。作为李大钊，你收到校方施压，同时学生请求公开声援……',
  choices: [
    { text: 'A. 公开发表文章声援学生', feedback: '正确！李大钊选择了公开发声援学生，以实际行动支持爱国运动。' },
    { text: 'B. 私下资助但保持低调', feedback: '部分正确。李大钊确实在幕后支持学生，但很快便公开发表文章。' },
    { text: 'C. 说服学生停止游行', feedback: '不符合历史。李大钊始终积极支持和引导学生的爱国运动。' },
  ],
}

// 章节起点和页序均从此处生成，章节内可包含多张课件。
const decemberChapters = [
  { title: '课程导入', pages: [
    { file: '01.png', alt: '深学全会精神 勇担青年使命' },
  ] },
  { title: '活动背景', pages: [
    { file: '02.png', alt: '活动背景' },
    { file: '03.png', alt: '本次党日学习重点方向' },
  ] },
  { title: '五中全会', pages: [
    { file: '04.png', alt: '深入学习贯彻二十届五中全会精神' },
    { file: '05.png', alt: '会议概况' },
    { file: '06.png', alt: '全会核心精神' },
    { file: '07.png', alt: '四大重点学习维度' },
    { file: '08.png', alt: '新时代青年党员如何作为' },
    { file: '09.png', alt: '视频学习｜五中全会《决定》', video: '/static/course/party/1220/plenary.mp4', play: { x: '72.1%', y: '49.8%' } },
  ] },
  { title: '亚太会议', pages: [
    { file: '10.png', alt: '学习贯彻亚太经合组织会议重要讲话精神' },
    { file: '11.png', alt: 'APEC会议概况' },
    { file: '12.png', alt: '四个坚持' },
    { file: '13.png', alt: '四大支柱' },
    { file: '14.png', alt: '视频学习｜APEC深圳会议', video: '/static/course/party/1220/apec-shenzhen.mp4', play: { x: '71.5%', y: '51.7%' } },
  ] },
  { title: '孙中山', pages: [
    { file: '15.png', alt: '学习纪念孙中山先生诞辰160周年大会讲话精神' },
    { file: '16.png', alt: '孙中山的历史功勋' },
    { file: '17.png', alt: '六种宝贵精神' },
    { file: '18.png', alt: '视频学习｜纪念孙中山先生诞辰160周年', video: '/static/course/party/1220/sun.mp4', play: { x: '75.8%', y: '45.2%' } },
  ] },
  { title: '心得分享', pages: [
    { file: '19.png', alt: '心得分享' },
  ] },
  { title: '漫漫长路', pages: [
    { file: '20.png', alt: '漫漫长路，现在开局' },
  ] },
]
const decemberSlides = decemberChapters.flatMap(({ pages }, chapter) =>
  pages.map(({ file, ...page }) => ({
    ...page, chapter, type: 'full-image', src: '/static/course/party/1220/' + file,
  }))
)

export const courseContent = {
  11: {
    heroTitle: '革命年代',
    heroHighlight: '青年榜样故事',
    heroSub: '革命年代青年榜样系列 · 人物故事互动课件',
    nodes: ['开篇', '目录', '榜样群像', '历史抉择·引入', '历史抉择·规则', '互动游戏1', '剧本杀·引入', '剧本杀·规则', '互动游戏2', '小结', '传承图'],
    sections: [
      { type: 'hero' },
      {
        type: 'full-image',
        src: '/static/course/catalog-slide.jpg',
        alt: '目录',
      },
      {
        type: 'block',
        variant: 'youth-portraits',
        heading: '革命年代的青年群像',
        paragraphs: [
          '在中国革命波澜壮阔的历程中，一代代青年以热血与理想投身救国救民的伟大事业。他们中有投身五四运动的先锋，有奔赴延安的知识分子，有在隐蔽战线奋斗的无名英雄。',
          '本课程通过人物故事，带领学习者走近那些照亮时代的青年榜样。',
        ],
      },
      {
        type: 'block',
        variant: 'hc-intro',
        heading: '一、引入',
        paragraphs: [
          '当年投身革命的刘启耀、张其德、毛泽民、何叔衡，都是二十多岁扛起重任的青年。敌人严密封锁苏区，缺粮、缺药、缺盐，无数游击队员挣扎在生死边缘，他们手中保管的金条、物资、财政资金，是整个根据地活下去的唯一希望。',
          '但现实的考验扑面而来：',
        ],
        questions: [
          '冻饿濒死时，能不能拿公款换一口饭？',
          '家人挨饿受苦，能不能动用公家物资接济亲人？',
          '面对商人利益诱惑、高层人情施压、敌人死亡恐吓，要不要放宽自己的原则？',
        ],
        closing:
          '这里没有标准答案，每一个选择，都是私心和初心的拉扯。接下来 30 分钟，我们就要化身这四位革命青年，亲身走完他们的人生岔路，看看自己会做出怎样的价值选择。',
      },
      {
        type: 'block',
        variant: 'hc-rules',
        heading: '二、游戏规则',
        rules: [
          {
            icon: '👥',
            text: '本轮游戏共划分 4 个小组，每组 3 人，各组对应刘启耀、张其德、毛泽民、何叔衡其中一位革命角色。',
          },
          {
            icon: '🔄',
            text: '整套活动包含三轮主线价值抉择。每一轮大屏上会公布角色所处的历史困境与三个选择。',
          },
          {
            icon: '💬',
            text: '组内所有成员需依次轮流发言，说出自己的选择及内心思考。',
          },
          {
            icon: '🏷️',
            text: '三轮全部完成后，根据每轮选择对应的正向、摇摆、失范标签，自动判定小组整体结局。',
          },
        ],
        roles: ['刘启耀', '张其德', '毛泽民', '何叔衡'],
        footer: '请先完成分组，下一页点击【开始游戏】进入历史抉择。',
      },
      { type: 'history-choice-game' },
      {
        type: 'block',
        variant: 'hc-intro',
        subheading: '时代背景铺垫',
        paragraphs: [
          '我们穿越到 1932 年闽浙赣苏区，国民党全面封锁边境，食盐、粮食、布匹、药品一票难求。在座 12 位同学，全部是苏区物资转运总站在岗青年工作人员。这座总站是数万军民活下去的生命线，毛泽民、张其德定下铁规：所有物资、账目必须公私分明、分毫不差、公开可查。',
          '可就在本月盘点时，站内出现两大怪事：小额粮油、粗布账面凭空变少，多本账本留下大量涂改痕迹。一时间全站人心大乱，所有人都在猜测真相：',
        ],
        questions: [
          '有人怀疑内部干部私分物资贪腐',
          '有人认定白区特务潜入破坏',
          '还有人猜测采购、库房内外勾结',
        ],
        closing:
          '上级特派督查组进驻总站，召集我们 12 名在岗人员集中问询，限时查清账目异常的全部真相。',
      },
      {
        type: 'block',
        variant: 'hc-rules',
        heading: '游戏规则',
        rules: [
          {
            icon: '👤',
            text: '角色分配：现在大家可点击链接输入房间号，查看专属人物剧本，每人固定一个身份，全程保密自己的个人秘密，公聊阶段可选择性隐瞒、坦白线索；',
          },
          {
            icon: '🔍',
            text: '推理流程：自我介绍 → 第一轮发布私人线索 → 全员公开问询举证 → 第二轮私人线索和公共线索 → 集体投票判定事件根源',
          },
        ],
        footer: '请确认全员已进入房间并领取角色，下一页点击【开始游戏】进入红色剧本杀。',
      },
      { type: 'script-murder-game' },
      {
        type: 'block',
        heading: '本课小结',
        paragraphs: [
          '革命年代的青年榜样，以理想和生命诠释了「青春向党」的深刻内涵。愿当代青年以史为鉴，传承红色基因，担当时代使命。',
        ],
      },
      {
        type: 'full-image',
        src: '/static/course/course-11-closing-poster.png',
        alt: '传承红色基因 · 青春向党',
      },
    ],
  },
  12: {
    chapters: decemberChapters.map(({ title }, index) => ({
      title, start: decemberSlides.findIndex(slide => slide.chapter === index),
    })),
    sections: decemberSlides,
  },
}

export const defaultNodes = ['开篇', '1919转折', '历史影像', '李大钊', '⚡互动游戏', '小结']

export const defaultSections = [
  {
    type: 'hero',
    title: '五四运动',
    highlight: '与新文化启蒙',
    sub: '沉浸式互动全景课件 · 向下滚动展开',
  },
  {
    type: 'block',
    heading: '1919 年：一个时代的转折',
    paragraphs: [
      '1919 年 5 月 4 日，北京学生三千余人齐聚天安门，高呼「外争主权、内除国贼」，掀起彻底反帝反封建的伟大爱国革命运动。',
    ],
    quote: '「铁肩担道义，妙手著文章。」—— 李大钊',
  },
  {
    type: 'video',
    heading: '历史影像',
    placeholder: '▶ 五四运动纪实（3:24）',
  },
  {
    type: 'block',
    heading: '李大钊：马克思主义先驱',
    paragraphs: [
      '李大钊是最早系统传播马克思主义的思想家之一，积极支持学生爱国运动。',
    ],
  },
  { type: 'single-game' },
  {
    type: 'block',
    heading: '本课小结',
    paragraphs: [
      '五四运动是中国近代史上具有里程碑意义的伟大事件。',
    ],
  },
]

export function parseHeroFromTitle(title) {
  if (title.includes('：')) {
    const [a, b] = title.split('：')
    return { title: a, highlight: b, sub: '沉浸式互动全景课件 · 向下滚动展开' }
  }
  return { title, highlight: '', sub: '沉浸式互动全景课件 · 向下滚动展开' }
}
