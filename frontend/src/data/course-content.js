export const courseNames = {
  1: '五四运动与新文化启蒙',
  4: '遵义会议：生死攸关转折点',
  7: '乡村振兴战略解读',
  10: '延安精神与党的优良作风',
  11: '革命年代青年榜样故事',
  12: '广外经贸学院十二月党日活动',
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
    partyTheme: true,
    heroTitle: '广东外语外贸大学',
    heroHighlight: '经济贸易学院',
    heroSub: '十二月党日 · 守初心，强本领，担使命',
    heroBadge: '主题党日',
    heroImage: '/static/course/party/campus_1.jpg',
    nodes: [
      '开篇', '议程', '章·守初心', '从严治党', '增强党性', '严的基调',
      '章·强本领', '四个坚持', '四大支柱', '章·担使命', '六种精神', '广外岗位',
      '一条主线', '视频', '心得', '收束',
    ],
    sections: [
      {
        type: 'party-hero',
        badge: '广东外语外贸大学 · 经济贸易学院',
        title: '十二月党日',
        subtitle: '守初心 · 强本领 · 担使命',
        lead: '深入学习三件大事：二十届五中全会精神，亚太经合组织第三十三次领导人非正式会议重要讲话精神，纪念孙中山先生诞辰160周年大会讲话精神。',
        image: '/static/course/party/campus_1.jpg',
      },
      {
        type: 'agenda',
        heading: '今天的学习议程',
        lead: '学院培养「双高两强」外向型经贸人才。党日把理论要点落到课堂、科研与涉外业务习惯上。',
        items: [
          {
            tag: '01',
            icon: '/static/course/party/ornament/shield.svg',
            title: '守初心',
            body: '学习二十届五中全会关于持之以恒推进全面从严治党的要求，抓住「两个答案」与增强党性。',
          },
          {
            tag: '02',
            icon: '/static/course/party/ornament/globe.svg',
            title: '强本领',
            body: '学习建设亚太共同体的「四个坚持」与经贸、联通、创新、发展四大支柱，对上国贸与数字经济专业能力。',
          },
          {
            tag: '03',
            icon: '/static/course/party/ornament/torch.svg',
            title: '担使命',
            body: '学习孙中山先生六种宝贵精神，接续爱国奋斗，把振兴中华写进广外经贸人的岗位行动。',
          },
        ],
        quote: '讲清要点，议清联系，评出行动。',
      },
      {
        type: 'chapter',
        tone: 'govern',
        no: '一',
        title: '守初心',
        subtitle: '持之以恒推进全面从严治党',
        image: '/static/course/party/hall.jpg',
        motif: '/static/course/party/ornament/shield.svg',
        note: '二十届五中全会精神',
      },
      {
        type: 'media',
        tone: 'govern',
        heading: '持之以恒推进全面从严治党',
        kicker: '二十届五中全会',
        image: '/static/course/party/hall_b.jpg',
        motif: '/static/course/party/ornament/shield.svg',
        paragraphs: [
          '全会鲜明主题是持之以恒推进全面从严治党。跳出治乱兴衰历史周期率，我们党给出的答案是人民监督和自我革命。',
          '对学院师生来说，「持之以恒」不是一阵风：组织生活、学术规范、材料报送、评审签字，都要经得起核对。',
        ],
        points: [
          '两个答案：人民监督，自我革命',
          '增强党性是根本性任务',
          '制度面前没有例外，程序面前没有特权',
        ],
        quote: '制度面前没有例外。',
      },
      {
        type: 'grid',
        tone: 'govern',
        heading: '增强党性，落在细节上',
        lead: '党性不是口号，是无人监督时的选择。经贸学院的课堂、论文、数据与涉外项目，都是检验场。',
        columns: 3,
        items: [
          { icon: '/static/course/party/ornament/shield.svg', title: '学术诚信', body: '引用可追溯，数据可复核，署名真实。学生先守诚信底线，教师先把关口把严。' },
          { icon: '/static/course/party/ornament/key.svg', title: '课堂与带教', body: '把课讲清楚、把学生带扎实；课程思政不是贴标签，而是把规则意识写进专业训练。' },
          { icon: '/static/course/party/ornament/stairs.svg', title: '材料与评审', body: '报送材料与评审意见经得起核；谁签字谁负责，不搞形式主义过场。' },
        ],
        quote: '党性，是无人监督时的选择。',
      },
      {
        type: 'prose',
        tone: 'govern',
        motif: '/static/course/party/ornament/key.svg',
        heading: '严的基调，怎么守初心',
        kicker: '组织生活 · 规范 · 服务',
        paragraphs: [
          '严不是整人，是把约束变成保护：保护党员声誉，保护学院公信，保护师生对规则的信任。',
          '结合学院日常，守初心可以落到三件事：组织生活不走过场；学术与财务规范留痕；服务师生标准公开。',
        ],
        points: [
          '组织生活：议题真实，发言具体，整改可追踪',
          '学术规范：开题、答辩、发表、署名，流程完整',
          '服务师生：办事指南公开，结果可查询，反馈有回音',
        ],
        quote: '严是约束，也是保护。',
      },
      {
        type: 'chapter',
        tone: 'open',
        no: '二',
        title: '强本领',
        subtitle: '建设亚太共同体，续写亚太奇迹',
        image: '/static/course/party/shenzhen.jpg',
        motif: '/static/course/party/ornament/globe.svg',
        note: 'APEC 第三十三次领导人非正式会议',
      },
      {
        type: 'media',
        tone: 'open',
        heading: '建设亚太共同体',
        kicker: '四个坚持',
        image: '/static/course/party/bridge.jpg',
        motif: '/static/course/party/ornament/bridge.svg',
        paragraphs: [
          '在亚太经合组织第三十三次领导人非正式会议上，习近平主席发表重要讲话，提出建设亚太共同体，续写「亚太奇迹」新篇章。',
          '四个坚持——和衷共济、开放融通、开拓创新、包容发展——既是区域合作方向，也是经贸学子读规则、谈合作、做项目的方法。',
        ],
        points: ['和衷共济', '开放融通', '开拓创新', '包容发展'],
        quote: '开放融通，是经贸人的看家本领。',
      },
      {
        type: 'grid',
        tone: 'open',
        heading: '四大支柱，对上我们的专业',
        lead: '学院有国际经济与贸易、经济学、税收学、财政学、数字经济等专业。把四大支柱翻译成可练的本领。',
        columns: 2,
        items: [
          { icon: '/static/course/party/ornament/globe.svg', title: '经贸', body: '读懂规则、关税与合规；在案例与模拟里练「算得清、讲得通」。' },
          { icon: '/static/course/party/ornament/bridge.svg', title: '联通', body: '关注供应链、物流与跨境电商链路；把「货通、数通、人通」想明白。' },
          { icon: '/static/course/party/ornament/nodes.svg', title: '创新', body: '数字贸易、绿色贸易正在改写交易方式；用新工具解释新现象。' },
          { icon: '/static/course/party/ornament/pillar.svg', title: '发展', body: '包容与可持续不是附加题；评估政策与企业行为时要看见更长远的成本与收益。' },
        ],
        quote: '看得懂，算得清，跟得上。',
      },
      {
        type: 'chapter',
        tone: 'heritage',
        no: '三',
        title: '担使命',
        subtitle: '纪念孙中山先生诞辰160周年',
        image: '/static/course/party/mausoleum.jpg',
        motif: '/static/course/party/ornament/torch.svg',
        note: '六种宝贵精神',
      },
      {
        type: 'media',
        tone: 'heritage',
        heading: '六种宝贵精神',
        kicker: '最好的纪念是接续奋斗',
        image: '/static/course/party/mausoleum_b.jpg',
        motif: '/static/course/party/ornament/scroll.svg',
        paragraphs: [
          '在纪念孙中山先生诞辰160周年大会上，讲话概括了爱国救国、心系民众、追求真理、百折不挠、倡导团结、胸怀天下等宝贵精神。',
          '对广外经贸师生而言，纪念不是背词条，而是把「振兴中华」写进专业选择、外语能力与涉外服务。',
        ],
        points: ['爱国救国', '心系民众', '追求真理', '百折不挠', '倡导团结', '胸怀天下'],
        quote: '最好的纪念，是接续奋斗。',
      },
      {
        type: 'bridge',
        tone: 'heritage',
        motif: '/static/course/party/ornament/torch.svg',
        heading: '爱国奋斗，落在广外经贸岗位',
        image: '/static/course/party/campus_2.jpg',
        kicker: '广东外语外贸大学 · 经济贸易学院',
        paragraphs: [
          '学院发端于外经贸人才培养传统，坚持「外语 + 经贸」融合，培养思想道德素质高、专业理论水平高，跨文化交际能力强、实践创新能力强的人才。',
          '学生把规则学扎实、把中国故事讲清楚；教师把课讲好、把研究做真；服务国家开放战略，从大学城这一站的岗位开始。',
        ],
        chips: ['双高两强', '国际经济与贸易', '数字经济', '开放型人才', '课程思政'],
        quote: '振兴中华，从我的专业做起。',
      },
      {
        type: 'prose',
        heading: '一条主线',
        kicker: '根 · 干 · 果',
        paragraphs: [
          '把三件大事收成一条线：守初心是根，强本领是干，担使命是果。',
          '根要扎进严的基调与党性；干要长成开放合作与专业能力；果要结在爱国奋斗与服务国家的行动上。',
        ],
        points: [
          '守初心：严的基调，增强党性',
          '强本领：开放合作，创新增长',
          '担使命：爱国奋斗，振兴中华',
        ],
        quote: '根深，干壮，果才实。',
      },
      {
        type: 'video',
        tone: 'open',
        heading: '视频学习',
        kicker: '建设亚太共同体',
        src: '/static/course/party/apec.mp4',
        paragraphs: [
          '观看微视频，抓住倡议与专业的连接点。看完后，用两句话准备交流：一句连专业，一句连行动。',
        ],
        points: [
          '哪一句倡议，连着我的专业？',
          '哪一种精神，我准备接过来？',
        ],
      },
      {
        type: 'reflect',
        heading: '谈心得',
        lead: '每人至少说清三件事：触动、改动、落地。说具体，不说空话。',
        prompts: [
          { title: '最触动的一句话', body: '来自全会、亚太合作还是六种精神？为什么触动你？' },
          { title: '打算改的一件事', body: '学习、科研、组织生活或涉外实践里，哪一件本周就能改？' },
          { title: '谁来做，何时完成', body: '写清责任人和完成时间，方便支部跟踪。' },
        ],
        quote: '严的基调守初心，开放合作强本领，爱国奋斗担使命。',
      },
      {
        type: 'party-close',
        title: '守初心，强本领，担使命',
        image: '/static/course/party/campus_spring.jpg',
        lines: [
          '广东外语外贸大学经济贸易学院',
          '十二月主题党日',
        ],
        quote: '把学习成效写进岗位，把岗位成绩献给时代。',
      },
    ],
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
