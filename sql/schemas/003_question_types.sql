-- 题型配置表
-- Table: t_question_types
-- 存储题型的基本配置信息

CREATE TABLE IF NOT EXISTS t_question_types (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '题型ID',
    type_code VARCHAR(50) NOT NULL UNIQUE COMMENT '题型代码',
    type_name VARCHAR(100) NOT NULL COMMENT '题型名称',
    score SMALLINT DEFAULT 0 COMMENT '默认分值',
    section_counts SMALLINT DEFAULT 0 COMMENT '题组数量',
    preface_text TEXT COMMENT '题目前置文本',
    created_at DATETIME(3) DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at DATETIME(3) DEFAULT NULL ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='题型配置表';

-- 创建索引
CREATE INDEX idx_question_types_type_code ON t_question_types(type_code);
CREATE INDEX idx_question_types_created_at ON t_question_types(created_at);

-- 注释
-- 题型配置表用于存储题型的基本配置信息
-- 系统固定支持4种题型，按id顺序：
--   1. 模仿朗读 (imitation_reading)
--   2. 听选信息 (listening_selection)
--   3. 回答问题 (question_answering)
--   4. 短文复述及提问 (passage_retelling)
--
-- 字段说明：
-- id: 题型ID（1-4，固定对应上述4种题型）
-- type_code: 题型代码（唯一标识，用于前端识别题型）
-- type_name: 题型名称（用于页面显示）
-- score: 默认分值
-- section_counts: 题组数量
-- preface_text: 题目前置文本（JSON格式，显示在题目前的提示文本和音频配置）
-- created_at: 创建时间
-- updated_at: 更新时间
--
-- 使用说明：
-- 1. 此表数据应在系统初始化时插入，通常有且仅有4条记录
-- 2. 前端获取练习模块列表时，从此表获取所有题型信息
-- 3. 每个题型的题目数量从 t_questions 表统计（条件：question_type=题型id AND usage_type=1 AND is_active=TRUE）
--
-- 题型说明：
-- 系统支持以下四种题型，每种题型的preface_text格式不同：
--
-- 1. imitation_reading (模仿朗读)
--    preface_text格式：JSON对象
--    {
--        "title_description": "一、模仿朗读。听下面短文，短文播放一遍，你有50秒钟的时间准备，然后模仿朗读，当听到开始录音的信号后，立即在50秒钟内的朗读短文，当听到要求停止录音的信号时，停止朗读。",
--        "audio_url": "音频文件URL"
--    }
--
-- 2. listening_selection (听选信息)
--    preface_text格式：JSON数组
--    [
--        {
--            "title_content": "二、信息获取。第一节，听选信息。听三段对话，每段播放两遍。各段播放后有两个问题。请根据所听到的问题和括号内的提示，选择正确的信息在8秒钟内口头回答。",
--            "audio_url": "音频文件URL"
--        },
--        {
--            "title_content": "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。",
--            "audio_url": "音频文件URL"
--        },
--        {
--            "title_content": "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。",
--            "audio_url": "音频文件URL"
--        },
--        {
--            "title_content": "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。",
--            "audio_url": "音频文件URL"
--        }
--    ]
--
-- 3. question_answering (回答问题)
--    preface_text格式：JSON对象
--    {
--        "audio_content": "第二节，回答问题。听下面一段短文，短文播放两遍，请根据所听内容，回答第7至第10四个问题。当听到开始录音的信号后，立即在8秒钟内口头回答。现在，你有15秒钟的时间阅读这四个问题。",
--        "audio_url": "音频文件URL"
--    }
--
-- 4. passage_retelling (短文复述及提问)
--    preface_text格式：JSON数组
--    [
--        {
--            "audio_content": "三、短文复述及提问。第一节，短文复述。",
--            "audio_url": "音频文件URL"
--        },
--        {
--            "audio_content": "第二节，提问。",
--            "audio_url": "音频文件URL"
--        }
--    ]