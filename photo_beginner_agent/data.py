"""Static knowledge templates for the beginner photography agent."""

SCENE_LIBRARY = {
    "cafe_checkin": {
        "label": "Cafe Check-in",
        "theme": "松弛感咖啡馆打卡",
        "style_keywords": ["自然", "韩系", "奶油色"],
        "outfits": ["浅色上衣", "牛仔裤", "简洁包包"],
        "props": ["咖啡杯", "书", "耳机"],
        "must_shots": [
            "门头站拍",
            "窗边半身",
            "桌面氛围细节",
            "手拿咖啡特写",
            "走路抓拍",
        ],
        "pose_prompts": [
            "侧身坐，眼神看窗外",
            "手拿咖啡轻挡下巴",
            "边走边回头，连拍 5 张",
        ],
        "cover_goal": "4:5 竖版半身，背景干净，杯子完整入镜",
        "social_hooks": ["周末探店", "松弛感", "拍照机位"],
    },
    "citywalk": {
        "label": "Citywalk",
        "theme": "城市街拍一日记录",
        "style_keywords": ["生活感", "街头", "轻复古"],
        "outfits": ["舒适外套", "运动鞋", "有质感的单品"],
        "props": ["咖啡", "报纸", "墨镜"],
        "must_shots": [
            "街角全身",
            "路牌合影",
            "过马路抓拍",
            "橱窗反射",
            "手部或鞋子细节",
        ],
        "pose_prompts": [
            "走路时不要看镜头",
            "站在路牌侧前方，身体转 45 度",
            "用橱窗反射拍一张氛围图",
        ],
        "cover_goal": "竖版全身图，街道纵深明显",
        "social_hooks": ["citywalk", "周末路线", "氛围感街拍"],
    },
    "travel_landmark": {
        "label": "Travel Landmark",
        "theme": "旅行地标打卡大片",
        "style_keywords": ["明亮", "纪念感", "旅行感"],
        "outfits": ["颜色干净的上衣", "轻便鞋", "适合走动的外套"],
        "props": ["地图", "相机", "太阳镜"],
        "must_shots": [
            "地标正面合影",
            "远景环境照",
            "侧身看景",
            "回头笑抓拍",
            "局部纪念物特写",
        ],
        "pose_prompts": [
            "人物不要挡住全部地标",
            "先拍横版交代场景，再补竖版封面",
            "抓拍回头或走路动作更自然",
        ],
        "cover_goal": "人物与地标同框的竖版纪念照",
        "social_hooks": ["旅行打卡", "景点拍照", "攻略感"],
    },
    "restaurant": {
        "label": "Restaurant",
        "theme": "精致探店出片局",
        "style_keywords": ["暖调", "氛围感", "精致生活"],
        "outfits": ["纯色上衣", "有质感饰品"],
        "props": ["餐具", "菜单", "饮品"],
        "must_shots": [
            "门口或招牌",
            "餐桌半身",
            "菜品俯拍",
            "举杯互动",
            "环境氛围",
        ],
        "pose_prompts": [
            "拿菜单或举杯能避免手尴尬",
            "先拍菜品，再拍人和菜同框",
            "注意不要让杂物进入桌面边缘",
        ],
        "cover_goal": "人物加菜品同框，暖调氛围明显",
        "social_hooks": ["探店", "约会餐厅", "好拍店"],
    },
    "beach_sunset": {
        "label": "Beach Sunset",
        "theme": "海边日落氛围大片",
        "style_keywords": ["日落", "胶片感", "自由松弛"],
        "outfits": ["浅色长裙", "亚麻衬衫", "草帽"],
        "props": ["墨镜", "披肩", "花束"],
        "must_shots": [
            "逆光剪影",
            "海边奔跑抓拍",
            "坐姿侧脸",
            "天空占比大的远景",
            "手部和浪花细节",
        ],
        "pose_prompts": [
            "逆光时人不要贴边站",
            "连拍跑动和转圈动作",
            "让天空至少占画面三分之一",
        ],
        "cover_goal": "4:5 竖版逆光半身或剪影",
        "social_hooks": ["海边日落", "假期感", "浪漫氛围"],
    },
}

PLATFORM_LIBRARY = {
    "xiaohongshu": {
        "label": "小红书",
        "caption_style": "口语、真实、有攻略感",
        "cover_ratio": "4:5",
        "default_publish_windows": ["周五 19:00", "周六 18:30", "周日 20:00"],
        "content_goal_map": {
            "save_and_like": "标题更像经验分享，封面要清楚告诉用户看点",
            "profile_growth": "标题更强调个人体验和前后对比",
            "store_visit": "正文加入地点、时间和拍照机位",
        },
    },
    "douyin": {
        "label": "抖音",
        "caption_style": "更短、更有节奏、强调情绪和结果",
        "cover_ratio": "9:16",
        "default_publish_windows": ["周五 20:30", "周六 17:30", "周日 19:30"],
        "content_goal_map": {
            "save_and_like": "封面和文案要更直接，突出前后反差和轻教程",
            "profile_growth": "强调同款和简单上手",
            "store_visit": "强调打卡点和具体场景",
        },
    },
    "instagram": {
        "label": "Instagram",
        "caption_style": "简短、氛围感、英文可混排",
        "cover_ratio": "4:5",
        "default_publish_windows": ["Fri 18:00", "Sat 11:00", "Sun 17:00"],
        "content_goal_map": {
            "save_and_like": "强调 mood 和 aesthetic",
            "profile_growth": "强调 consistent visual identity",
            "store_visit": "强调 location vibe",
        },
    },
}

ISSUE_LIBRARY = {
    "background_clutter": {
        "label": "背景太乱",
        "actions": ["往左或往右挪一步，先避开垃圾桶或路人", "让人物靠近干净背景，再拍竖图"],
    },
    "awkward_pose": {
        "label": "动作尴尬",
        "actions": ["给手一个任务：拿杯子、摸头发、看手机", "改拍走路、回头、坐下这类动态动作"],
    },
    "flat_light": {
        "label": "光线平",
        "actions": ["靠近窗边或门口，优先用侧面自然光", "别站在顶灯正下方，容易显脸平"],
    },
    "short_legs": {
        "label": "腿不够长",
        "actions": ["手机放低一点，从腰部以下高度拍", "人物后退半步，腿部离镜头更近"],
    },
    "face_too_close": {
        "label": "脸太近显大",
        "actions": ["摄影的人往后退半步", "优先拍半身或全身，不要怼脸"],
    },
    "crowded_scene": {
        "label": "人太多",
        "actions": ["先拍近景和细节图，减少背景信息", "等 10 到 20 秒抓一个背景空一点的瞬间"],
    },
}
