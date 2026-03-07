-- 试题表
-- Table: t_questions
-- 存储试题的基本信息和内容

CREATE TABLE IF NOT EXISTS t_questions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '题目ID',
    question_type TINYINT NOT NULL COMMENT '题型（关联t_question_types表的id）：1=模仿朗读, 2=听选信息, 3=回答问题, 4=短文复述及提问',
    usage_type TINYINT DEFAULT 0 COMMENT '题目用途：0=未指定, 1=专项练习, 2=试卷',
    difficulty TINYINT DEFAULT 3 COMMENT '难度等级 1-5',
    title VARCHAR(200) NOT NULL COMMENT '题目标题',
    content_json JSON NOT NULL COMMENT '题目内容和配置',
    is_active BOOLEAN DEFAULT TRUE COMMENT '是否启用',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='试题表';

-- 创建索引
CREATE INDEX idx_questions_question_type ON t_questions(question_type);
CREATE INDEX idx_questions_usage_type ON t_questions(usage_type);
CREATE INDEX idx_questions_difficulty ON t_questions(difficulty);
CREATE INDEX idx_questions_is_active ON t_questions(is_active);
CREATE INDEX idx_questions_created_at ON t_questions(created_at);

-- 注释
-- 试题表用于存储试题的基本信息和内容
-- id: 题目ID
-- question_type: 题型（关联t_question_types表的id，1=模仿朗读, 2=听选信息, 3=回答问题, 4=短文复述及提问）
-- usage_type: 题目用途（0=未指定, 1=专项练习, 2=试卷）
--   - usage_type=1: 专项练习题目，用于练习模块
--   - usage_type=2: 试卷题目，用于考试
-- difficulty: 难度等级（1-5，1最简单，5最难）
-- title: 题目标题
-- content_json: 题目内容和配置（JSON格式，不同题型格式不同）
-- is_active: 是否启用（TRUE=启用，FALSE=禁用，只有启用的题目才会在接口中返回）
-- created_at: 创建时间
-- updated_at: 更新时间
--
-- 查询说明：
-- 1. 获取练习模块题目数量时，查询条件：question_type=题型id AND usage_type=1 AND is_active=TRUE
-- 2. 获取试卷题目时，查询条件：usage_type=2 AND is_active=TRUE
--
-- content_json 字段格式说明：
-- 不同题型的 content_json 格式不同，具体如下：
--
-- 1. 模仿朗读 (question_type=1)
--    content_json 格式：JSON对象
--    {
--        "content": "需要模仿朗读的文本内容",
--        "audio_url": "音频文件URL"
--    }
--    示例：
--    {
--        "content": "Do you want to be my pen friend? My name is Kate. I'm a student from Sunshine Middle School. I'm 12 years old. I'm a tall girl with long brown hair. I live with my family in London. I love doing sports and I'm good at tennis. Please write to me.",
--        "audio_url": "https://example.com/audio/kate_introduction.mp3"
--    }
--
-- 2. 听选信息 (question_type=2)
--    content_json 格式：JSON数组，包含3个对话对象
--    [
--        {
--            "text": {
--                "content": "对话文本内容或提示信息",
--                "audio_url": "对话音频文件URL"
--            },
--            "questions": [
--                {
--                    "content": "第一个问题的内容",
--                    "audio_url": "第一个问题的音频文件URL"
--                },
--                {
--                    "content": "第二个问题的内容",
--                    "audio_url": "第二个问题的音频文件URL"
--                }
--            ]
--        },
--        {
--            "text": {
--                "content": "第二段对话文本内容或提示信息",
--                "audio_url": "第二段对话音频文件URL"
--            },
--            "questions": [
--                {
--                    "content": "第三个问题的内容",
--                    "audio_url": "第三个问题的音频文件URL"
--                },
--                {
--                    "content": "第四个问题的内容",
--                    "audio_url": "第四个问题的音频文件URL"
--                }
--            ]
--        },
--        {
--            "text": {
--                "content": "第三段对话文本内容或提示信息",
--                "audio_url": "第三段对话音频文件URL"
--            },
--            "questions": [
--                {
--                    "content": "第五个问题的内容",
--                    "audio_url": "第五个问题的音频文件URL"
--                },
--                {
--                    "content": "第六个问题的内容",
--                    "audio_url": "第六个问题的音频文件URL"
--                }
--            ]
--        }
--    ]
--    说明：
--    - 数组固定包含3个对象，对应三段对话
--    - 每个对象包含 text 和 questions 两个字段
--    - text 字段包含对话的文本内容和音频URL
--    - questions 字段是一个数组，固定包含2个问题对象
--    - 每个问题对象包含问题的文本内容和音频URL
--
-- 3. 回答问题 (question_type=3)
--    content_json 格式：JSON对象
--    {
--        "text": {
--            "content": "短文文本内容或提示信息",
--            "audio_url": "短文音频文件URL"
--        },
--        "questions": [
--            {
--                "content": "第一个问题的内容",
--                "audio_url": "第一个问题的音频文件URL（可为空字符串）"
--            },
--            {
--                "content": "第二个问题的内容",
--                "audio_url": "第二个问题的音频文件URL（可为空字符串）"
--            },
--            {
--                "content": "第三个问题的内容",
--                "audio_url": "第三个问题的音频文件URL（可为空字符串）"
--            },
--            {
--                "content": "第四个问题的内容",
--                "audio_url": "第四个问题的音频文件URL（可为空字符串）"
--            }
--        ]
--    }
--    说明：
--    - 固定包含 text 和 questions 两个字段
--    - text 字段包含短文的文本内容和音频URL
--    - questions 字段是一个数组，固定包含4个问题对象
--    - 每个问题对象包含问题的文本内容和音频URL（audio_url 可为空字符串）
--
-- 4. 短文复述及提问 (question_type=4)
--    content_json 格式：JSON对象
--    {
--        "text": {
--            "theme": "主题描述（中文）",
--            "example": "示例文本内容（英文短文）",
--            "img_url": "图片URL"
--        },
--        "questions": [
--            {
--                "content": "第一个问题的内容（中文）",
--                "audio_url": "第一个问题的音频文件URL"
--            },
--            {
--                "content": "第二个问题的内容（中文）",
--                "audio_url": "第二个问题的音频文件URL"
--            }
--        ]
--    }
--    说明：
--    - 固定包含 text 和 questions 两个字段
--    - text 字段是一个对象，包含 theme（主题）、example（示例文本）和 img_url（图片URL）
--    - questions 字段是一个数组，固定包含2个问题对象
--    - 每个问题对象包含问题的文本内容（content）和音频URL（audio_url）
--    示例：
--    {
--        "text": {
--            "theme": "Mike介绍他和朋友们去散步的计划",
--            "example": "Mike plans to walk to the park near their school with his friends. They often go there on weekends to enjoy the fresh air and see the animals.",
--            "img_url": "https://example.com/images/park_scene.jpg"
--        },
--        "questions": [
--            {
--                "content": "你想知道他们经常去公园散步吗，你问Mike：",
--                "audio_url": "https://example.com/audio/question1.mp3"
--            },
--            {
--                "content": "你想知道公园里有什么动物，你问Mike：",
--                "audio_url": "https://example.com/audio/question2.mp3"
--            }
--        ]
--    }