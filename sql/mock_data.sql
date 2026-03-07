-- Mock Data for EchoValley API
-- 此文件包含开发测试用的模拟数据
-- 在项目启动时会自动执行此文件插入数据
--
-- 注意：本文件使用虚拟外键（所有外键关系通过注释说明，不使用实际的FOREIGN KEY约束）
-- 数据插入顺序按照虚拟外键依赖关系：
-- 1. t_question_types (无依赖)
-- 2. t_users (无依赖)
-- 3. t_students (无依赖)
-- 4. t_questions (依赖: t_question_types.id -> question_type)
-- 5. t_exam_papers (依赖: t_users.id -> created_by)
-- 6. t_paper_questions (依赖: t_exam_papers.id -> paper_id, t_questions.id -> question_id, t_question_types.id -> question_type)
-- 7. t_practice_sessions (依赖: t_students.id -> user_id, t_exam_papers.id -> exam_paper_id)
-- 8. t_answer_records (依赖: t_practice_sessions.id -> session_id, t_students.id -> user_id, t_questions.id -> question_id, t_question_types.id -> question_type)

-- 设置字符集
SET NAMES utf8mb4;
SET CHARACTER SET utf8mb4;

-- 清空现有数据（可选，根据需要调整）
-- 注意：如果启用以下 DELETE 语句，会清空所有现有数据
-- 如果不想清空数据，可以注释掉这些语句，使用 INSERT ... ON DUPLICATE KEY UPDATE 来更新数据
-- DELETE FROM t_answer_records;
-- DELETE FROM t_practice_sessions;
-- DELETE FROM t_paper_questions;
-- DELETE FROM t_exam_papers;
-- DELETE FROM t_questions;
-- DELETE FROM t_question_types;
-- DELETE FROM t_students;
-- DELETE FROM t_users;

-- 删除特定 id 的题目数据，确保能正确插入（避免 ON DUPLICATE KEY UPDATE 更新错误数据）
DELETE FROM t_questions WHERE id IN (1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18);

-- ============================================
-- 1. 插入题型配置数据
-- ============================================
-- 表: t_question_types
-- 外键依赖: 无
-- 注意：明确指定id，确保id为1,2,3,4，对应question_type的值
INSERT INTO t_question_types (id, type_code, type_name, score, section_counts, preface_text) VALUES
(1, 'imitation_reading', '模仿朗读', 10, 1, '{"title_description": "一、模仿朗读。听下面短文，短文播放一遍，你有50秒钟的时间准备，然后模仿朗读，当听到开始录音的信号后，立即在50秒钟内的朗读短文，当听到要求停止录音的信号时，停止朗读。", "audio_url": "https://example.com/audio/imitation_reading.mp3"}'),
(2, 'listening_selection', '听选信息', 15, 3, '[{"title_content": "二、信息获取。第一节，听选信息。听三段对话，每段播放两遍。各段播放后有两个问题。请根据所听到的问题和括号内的提示，选择正确的信息在8秒钟内口头回答。", "audio_url": "https://example.com/audio/listening_selection_intro.mp3"}, {"title_content": "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/listening_selection_1.mp3"}, {"title_content": "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/listening_selection_2.mp3"}, {"title_content": "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/listening_selection_3.mp3"}]'),
(3, 'question_answering', '回答问题', 20, 2, '{"audio_content": "第二节，回答问题。听下面一段短文，短文播放两遍，请根据所听内容，回答第7至第10四个问题。当听到开始录音的信号后，立即在8秒钟内口头回答。现在，你有15秒钟的时间阅读这四个问题。", "audio_url": "https://example.com/audio/question_answering.mp3"}'),
(4, 'passage_retelling', '短文复述及提问', 25, 1, '[{"audio_content": "三、短文复述及提问。第一节，短文复述。", "audio_url": "https://example.com/audio/passage_retelling_1.mp3"}, {"audio_content": "第二节，提问。", "audio_url": "https://example.com/audio/passage_retelling_2.mp3"}]')
ON DUPLICATE KEY UPDATE
    type_code = VALUES(type_code),
    type_name = VALUES(type_name),
    score = VALUES(score),
    section_counts = VALUES(section_counts),
    preface_text = VALUES(preface_text);

-- ============================================
-- 2. 插入用户数据（教师/管理员）
-- ============================================
-- 表: t_users
-- 外键依赖: 无
-- 密码: 1004 (使用bcrypt加密，占位符将在代码中替换)
INSERT IGNORE INTO t_users (id, username, email, hashed_password, full_name, is_active, is_superuser) VALUES
(1, 'admin', 'admin@echovalley.com', '$2b$12$PLACEHOLDER_USER', '管理员', TRUE, TRUE),
(2, 'Erin', 'erin@echovalley.com', '$2b$12$PLACEHOLDER_USER', 'Erin', TRUE, FALSE);

-- ============================================
-- 3. 插入学生数据
-- ============================================
-- 表: t_students
-- 外键依赖: 无
-- 密码: 1004 (使用bcrypt加密，占位符将在代码中替换)
INSERT IGNORE INTO t_students (id, student_id, password_hash, real_name, grade) VALUES
(1, '2024001', '$2b$12$PLACEHOLDER_STUDENT', '王小明', 7),
(2, '2024002', '$2b$12$PLACEHOLDER_STUDENT', '李婷婷', 7),
(3, '2024003', '$2b$12$PLACEHOLDER_STUDENT', '张杰', 7),
(4, '2024004', '$2b$12$PLACEHOLDER_STUDENT', '刘芳', 8),
(5, '2024005', '$2b$12$PLACEHOLDER_STUDENT', '陈强', 8),
(6, '2024006', '$2b$12$PLACEHOLDER_STUDENT', '杨洋', 8),
(7, '2024007', '$2b$12$PLACEHOLDER_STUDENT', '赵敏', 9),
(8, '2024008', '$2b$12$PLACEHOLDER_STUDENT', '周杰', 9),
(9, '2024009', '$2b$12$PLACEHOLDER_STUDENT', '吴磊', 9),
(10, '2024010', '$2b$12$PLACEHOLDER_STUDENT', '郑爽', 9),
(11, '2024011', '$2b$12$PLACEHOLDER_STUDENT', '孙丽', 7),
(12, '2024012', '$2b$12$PLACEHOLDER_STUDENT', '钱多多', 7),
(13, 'erin', '$2b$12$PLACEHOLDER_STUDENT', 'Erin', 7);

-- ============================================
-- 4. 插入题目数据
-- ============================================
-- 表: t_questions
-- 外键依赖: question_type -> t_question_types.id
-- 注意：在执行插入前，已删除特定 id 的记录（第33行），使用 REPLACE INTO 确保数据能正确插入
-- 练习 - 模仿朗读（question_type=1对应t_question_types表中id=1的模仿朗读）
-- 注意：content_json 格式必须符合 004_questions.sql 中的规范：
-- {
--     "content": "需要模仿朗读的文本内容",
--     "audio_url": "音频文件URL"
-- }
-- 要求：usage_type=1（专项练习），is_active=TRUE（启用状态）
-- 使用 REPLACE INTO 确保数据能正确插入（如果 id 已存在则替换）
REPLACE INTO t_questions (id, question_type, usage_type, difficulty, title, content_json, is_active) VALUES
(1, 1, 1, 1, 'Unit 1 - 日常对话模仿朗读', '{"content": "Do you want to be my pen friend? My name is Kate. I\'m a student from Sunshine Middle School. I\'m 12 years old. I\'m a tall girl with long brown hair. I live with my family in London. I love doing sports and I\'m good at tennis. Please write to me.", "audio_url": "https://example.com/audio/unit1_daily_conversation.mp3"}', TRUE),
(2, 1, 1, 2, 'Unit 2 - 校园生活模仿朗读', '{"content": "Hello, everyone! Welcome to our school. Our school is very beautiful. We have a big library, a modern gym, and many classrooms. Students here are friendly and teachers are kind. We study hard and enjoy our school life every day.", "audio_url": "https://example.com/audio/unit2_school_life.mp3"}', TRUE);
-- 练习 - 听选信息（question_type=2对应t_question_types表中id=2的听选信息）
-- 注意：content_json 格式必须符合 004_questions.sql 中的规范：
-- 数组格式，包含3个对话对象，每个对象包含 text 和 questions 字段
-- 要求：usage_type=1（专项练习），is_active=TRUE（启用状态）
REPLACE INTO t_questions (id, question_type, usage_type, difficulty, title, content_json, is_active) VALUES
(5, 2, 1, 1, 'Unit 1 - 听短对话选图', '[{"text": {"content": "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit1_dialog1.mp3"}, "questions": [{"content": "问题1：What is the man looking for? (A. A book B. A pen C. A bag)", "audio_url": "https://example.com/audio/unit1_question1.mp3"}, {"content": "问题2：Where does the conversation take place? (A. In a library B. In a shop C. In a school)", "audio_url": "https://example.com/audio/unit1_question2.mp3"}]}, {"text": {"content": "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit1_dialog2.mp3"}, "questions": [{"content": "问题3：What time does the movie start? (A. 7:00 B. 7:30 C. 8:00)", "audio_url": "https://example.com/audio/unit1_question3.mp3"}, {"content": "问题4：How much are the tickets? (A. $10 B. $15 C. $20)", "audio_url": "https://example.com/audio/unit1_question4.mp3"}]}, {"text": {"content": "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit1_dialog3.mp3"}, "questions": [{"content": "问题5：What is the weather like today? (A. Sunny B. Rainy C. Cloudy)", "audio_url": "https://example.com/audio/unit1_question5.mp3"}, {"content": "问题6：What will they do tomorrow? (A. Go swimming B. Stay at home C. Visit a friend)", "audio_url": "https://example.com/audio/unit1_question6.mp3"}]}]', TRUE),
(6, 2, 1, 3, 'Unit 2 - 听长对话选答案', '[{"text": {"content": "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit2_dialog1.mp3"}, "questions": [{"content": "问题1：What is the main topic of the conversation? (A. School life B. Weekend plans C. Hobbies)", "audio_url": "https://example.com/audio/unit2_question1.mp3"}, {"content": "问题2：When will they meet? (A. Friday B. Saturday C. Sunday)", "audio_url": "https://example.com/audio/unit2_question2.mp3"}]}, {"text": {"content": "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit2_dialog2.mp3"}, "questions": [{"content": "问题3：What does the woman want to buy? (A. A dress B. A jacket C. A shirt)", "audio_url": "https://example.com/audio/unit2_question3.mp3"}, {"content": "问题4：What color does she prefer? (A. Red B. Blue C. Green)", "audio_url": "https://example.com/audio/unit2_question4.mp3"}]}, {"text": {"content": "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit2_dialog3.mp3"}, "questions": [{"content": "问题5：Where are they going? (A. To a park B. To a museum C. To a cinema)", "audio_url": "https://example.com/audio/unit2_question5.mp3"}, {"content": "问题6：How will they get there? (A. By bus B. By car C. By bike)", "audio_url": "https://example.com/audio/unit2_question6.mp3"}]}]', TRUE),
(7, 2, 1, 5, 'Unit 3 - 听短文选信息', '[{"text": {"content": "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit3_dialog1.mp3"}, "questions": [{"content": "问题1：What is the speaker talking about? (A. A trip B. A party C. A class)", "audio_url": "https://example.com/audio/unit3_question1.mp3"}, {"content": "问题2：How many people are mentioned? (A. Two B. Three C. Four)", "audio_url": "https://example.com/audio/unit3_question2.mp3"}]}, {"text": {"content": "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit3_dialog2.mp3"}, "questions": [{"content": "问题3：What happened last week? (A. A test B. A competition C. A meeting)", "audio_url": "https://example.com/audio/unit3_question3.mp3"}, {"content": "问题4：Who won the competition? (A. Tom B. Mary C. John)", "audio_url": "https://example.com/audio/unit3_question4.mp3"}]}, {"text": {"content": "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit3_dialog3.mp3"}, "questions": [{"content": "问题5：What is the main idea? (A. Health B. Sports C. Food)", "audio_url": "https://example.com/audio/unit3_question5.mp3"}, {"content": "问题6：What suggestion is given? (A. Exercise more B. Eat less C. Sleep early)", "audio_url": "https://example.com/audio/unit3_question6.mp3"}]}]', TRUE),
(8, 2, 1, 5, 'Unit 4 - 听新闻选要点', '[{"text": {"content": "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit4_dialog1.mp3"}, "questions": [{"content": "问题1：What is the news about? (A. Weather B. Traffic C. Sports)", "audio_url": "https://example.com/audio/unit4_question1.mp3"}, {"content": "问题2：When did it happen? (A. Yesterday B. Today C. Tomorrow)", "audio_url": "https://example.com/audio/unit4_question2.mp3"}]}, {"text": {"content": "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit4_dialog2.mp3"}, "questions": [{"content": "问题3：Where did the event take place? (A. In Beijing B. In Shanghai C. In Guangzhou)", "audio_url": "https://example.com/audio/unit4_question3.mp3"}, {"content": "问题4：How many people were involved? (A. 10 B. 20 C. 30)", "audio_url": "https://example.com/audio/unit4_question4.mp3"}]}, {"text": {"content": "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/unit4_dialog3.mp3"}, "questions": [{"content": "问题5：What was the result? (A. Success B. Failure C. Postponed)", "audio_url": "https://example.com/audio/unit4_question5.mp3"}, {"content": "问题6：What will happen next? (A. A meeting B. A report C. A celebration)", "audio_url": "https://example.com/audio/unit4_question6.mp3"}]}]', TRUE);

-- 练习 - 回答问题（question_type=3对应t_question_types表中id=3的回答问题）
-- 注意：content_json 格式必须符合 004_questions.sql 中的规范：
-- 对象格式，包含 text 和 questions 字段
-- text 字段包含短文的文本内容和音频URL
-- questions 字段是一个数组，固定包含4个问题对象
-- 要求：usage_type=1（专项练习），is_active=TRUE（启用状态）
REPLACE INTO t_questions (id, question_type, usage_type, difficulty, title, content_json, is_active) VALUES
(9, 3, 1, 1, 'Unit 1 - 回答简单问题', '{"text": {"content": "听下面一段短文，短文播放两遍，请根据所听内容，回答第1至第4四个问题。当听到开始录音的信号后，立即在8秒钟内口头回答。", "audio_url": "https://example.com/audio/unit1_passage.mp3"}, "questions": [{"content": "问题1：What is the main topic of the passage?", "audio_url": ""}, {"content": "问题2：How many people are mentioned in the passage?", "audio_url": ""}, {"content": "问题3：Where does the story take place?", "audio_url": ""}, {"content": "问题4：What is the conclusion of the passage?", "audio_url": ""}]}', TRUE),
(10, 3, 1, 3, 'Unit 2 - 回答开放性问题', '{"text": {"content": "听下面一段短文，短文播放两遍，请根据所听内容，回答第1至第4四个问题。当听到开始录音的信号后，立即在8秒钟内口头回答。", "audio_url": "https://example.com/audio/unit2_passage.mp3"}, "questions": [{"content": "问题1：What is the speaker\'s opinion about the topic?", "audio_url": ""}, {"content": "问题2：What examples does the speaker give?", "audio_url": ""}, {"content": "问题3：What is the speaker\'s suggestion?", "audio_url": ""}, {"content": "问题4：What can we learn from the passage?", "audio_url": ""}]}', TRUE),
(11, 3, 1, 5, 'Unit 3 - 回答复杂问题', '{"text": {"content": "听下面一段短文，短文播放两遍，请根据所听内容，回答第1至第4四个问题。当听到开始录音的信号后，立即在8秒钟内口头回答。", "audio_url": "https://example.com/audio/unit3_passage.mp3"}, "questions": [{"content": "问题1：What is the main idea of the passage?", "audio_url": ""}, {"content": "问题2：What are the key points mentioned?", "audio_url": ""}, {"content": "问题3：What is the relationship between the ideas?", "audio_url": ""}, {"content": "问题4：What is the author\'s purpose in writing this passage?", "audio_url": ""}]}', TRUE);

-- 练习 - 短文复述及提问（question_type=4对应t_question_types表中id=4的短文复述及提问）
-- 注意：content_json 格式必须符合 004_questions.sql 中的规范：
-- 对象格式，包含 text 和 questions 字段
-- text 字段包含 theme（主题）、example（示例文本）和 img_url（图片URL）
-- questions 字段是一个数组，固定包含2个问题对象
-- 要求：usage_type=1（专项练习），is_active=TRUE（启用状态）
REPLACE INTO t_questions (id, question_type, usage_type, difficulty, title, content_json, is_active) VALUES
(12, 4, 1, 3, 'Unit 1 - 短文复述基础', '{"text": {"theme": "Mike介绍他和朋友们去散步的计划", "example": "Mike plans to walk to the park near their school with his friends. They often go there on weekends to enjoy the fresh air and see the animals. The park is very beautiful with many trees and flowers.", "img_url": "https://example.com/images/unit1_park_scene.jpg"}, "questions": [{"content": "你想知道他们经常去公园散步吗，你问Mike：", "audio_url": "https://example.com/audio/unit1_question1.mp3"}, {"content": "你想知道公园里有什么动物，你问Mike：", "audio_url": "https://example.com/audio/unit1_question2.mp3"}]}', TRUE),
(13, 4, 1, 5, 'Unit 2 - 短文复述进阶', '{"text": {"theme": "Sarah介绍她的周末活动", "example": "Sarah likes to spend her weekends reading books in the library. She usually goes there with her best friend Lucy. They read different kinds of books and sometimes discuss what they have read.", "img_url": "https://example.com/images/unit2_library_scene.jpg"}, "questions": [{"content": "你想知道Sarah周末通常做什么，你问Sarah：", "audio_url": "https://example.com/audio/unit2_question1.mp3"}, {"content": "你想知道她们读什么类型的书，你问Sarah：", "audio_url": "https://example.com/audio/unit2_question2.mp3"}]}', TRUE),
(14, 4, 1, 5, 'Unit 3 - 短文复述及提问', '{"text": {"theme": "Tom描述他的学校生活", "example": "Tom is a student at Sunshine Middle School. He enjoys playing basketball with his classmates after school. They have a basketball team and practice every Tuesday and Thursday afternoon.", "img_url": "https://example.com/images/unit3_school_scene.jpg"}, "questions": [{"content": "你想知道Tom喜欢什么运动，你问Tom：", "audio_url": "https://example.com/audio/unit3_question1.mp3"}, {"content": "你想知道他们什么时候练习，你问Tom：", "audio_url": "https://example.com/audio/unit3_question2.mp3"}]}', TRUE);

-- 试卷题目（usage_type=2表示试卷）
REPLACE INTO t_questions (id, question_type, usage_type, difficulty, title, content_json, is_active) VALUES
(15, 1, 2, 3, '期中考试 - 模仿朗读题', '{"content": "Good morning, class! Today we are going to learn about the weather. The weather is very important in our daily life. When it is sunny, we can go out to play. When it is rainy, we need to take an umbrella. Let\'s learn more about different kinds of weather.", "audio_url": "https://example.com/audio/midterm_imitation_reading.mp3"}', TRUE),
(16, 2, 2, 3, '期中考试 - 听选信息题', '[{"text": {"content": "听第一段对话，回答第1至2两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/midterm_dialog1.mp3"}, "questions": [{"content": "问题1：What is the conversation mainly about? (A. School B. Family C. Friends)", "audio_url": "https://example.com/audio/midterm_question1.mp3"}, {"content": "问题2：How does the speaker feel? (A. Happy B. Sad C. Worried)", "audio_url": "https://example.com/audio/midterm_question2.mp3"}]}, {"text": {"content": "听第二段对话，回答第3至4两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/midterm_dialog2.mp3"}, "questions": [{"content": "问题3：What are they discussing? (A. A plan B. A problem C. A story)", "audio_url": "https://example.com/audio/midterm_question3.mp3"}, {"content": "问题4：What is the solution? (A. Wait B. Act now C. Give up)", "audio_url": "https://example.com/audio/midterm_question4.mp3"}]}, {"text": {"content": "听第三段对话，回答第5至6两个问题。现在你有10秒的阅题时间。", "audio_url": "https://example.com/audio/midterm_dialog3.mp3"}, "questions": [{"content": "问题5：What is the main topic? (A. Study B. Work C. Travel)", "audio_url": "https://example.com/audio/midterm_question5.mp3"}, {"content": "问题6：What is the conclusion? (A. Agree B. Disagree C. Not sure)", "audio_url": "https://example.com/audio/midterm_question6.mp3"}]}]', TRUE),
(17, 3, 2, 3, '期中考试 - 回答问题时', '{"text": {"content": "听下面一段短文，短文播放两遍，请根据所听内容，回答第1至第4四个问题。当听到开始录音的信号后，立即在8秒钟内口头回答。", "audio_url": "https://example.com/audio/midterm_passage.mp3"}, "questions": [{"content": "问题1：What is the main subject of the passage?", "audio_url": ""}, {"content": "问题2：What details are provided in the passage?", "audio_url": ""}, {"content": "问题3：What is the significance of the information?", "audio_url": ""}, {"content": "问题4：What is the overall message?", "audio_url": ""}]}', TRUE),
(18, 4, 2, 3, '期中考试 - 短文复述题', '{"text": {"theme": "Emma介绍她的家庭旅行计划", "example": "Emma\'s family is planning a trip to the beach this summer. They want to stay there for three days and enjoy swimming, sunbathing, and building sandcastles. Emma is very excited about this trip.", "img_url": "https://example.com/images/midterm_beach_scene.jpg"}, "questions": [{"content": "你想知道Emma的家庭计划去哪里旅行，你问Emma：", "audio_url": "https://example.com/audio/midterm_question1.mp3"}, {"content": "你想知道他们打算在那里做什么，你问Emma：", "audio_url": "https://example.com/audio/midterm_question2.mp3"}]}', TRUE);

-- ============================================
-- 5. 插入试卷数据
-- ============================================
-- 表: t_exam_papers
-- 外键依赖: created_by -> t_users.id
INSERT IGNORE INTO t_exam_papers (id, name, description, section_config, time_limit, total_score, is_active, created_by) VALUES
(1, '期中考试试卷', '期中考试综合测试卷', '{"section1": {"count": 1, "score": 20}, "section2": {"count": 3, "score": 15}, "section3": {"count": 2, "score": 20}, "section4": {"count": 1, "score": 15}}', 1200, 100, TRUE, 1),
(2, '期末考试试卷', '期末考试综合测试卷', '{"section1": {"count": 1, "score": 20}, "section2": {"count": 3, "score": 15}, "section3": {"count": 2, "score": 20}, "section4": {"count": 1, "score": 15}}', 1200, 100, TRUE, 1),
(3, '模拟考试试卷', '模拟考试综合测试卷', '{"section1": {"count": 1, "score": 20}, "section2": {"count": 3, "score": 15}, "section3": {"count": 2, "score": 20}, "section4": {"count": 1, "score": 15}}', 1200, 100, TRUE, 1),
(4, '单元测试试卷', '单元测试综合测试卷', '{"section1": {"count": 1, "score": 20}, "section2": {"count": 3, "score": 15}, "section3": {"count": 2, "score": 20}, "section4": {"count": 1, "score": 15}}', 1200, 100, TRUE, 1);

-- ============================================
-- 6. 插入试卷题目关系数据
-- ============================================
-- 表: t_paper_questions
-- 外键依赖: paper_id -> t_exam_papers.id, question_id -> t_questions.id, question_type -> t_question_types.id
-- 将试卷1（期中考试）关联到题目15-18
INSERT IGNORE INTO t_paper_questions (paper_id, question_id, question_type, section, order_num, max_score) VALUES
(1, 15, 1, 1, 1, 20.00),
(1, 16, 2, 2, 1, 15.00),
(1, 17, 3, 3, 1, 20.00),
(1, 18, 4, 4, 1, 15.00);

-- ============================================
-- 7. 插入练习会话数据（可选）
-- ============================================
-- 表: t_practice_sessions
-- 外键依赖: user_id -> t_students.id, exam_paper_id -> t_exam_papers.id
-- 注意：此部分为可选数据，可根据需要启用
-- INSERT IGNORE INTO t_practice_sessions (id, user_id, mode, exam_paper_id, total_score, total_time_spent, status) VALUES
-- (1, 1, 0, 1, 85.50, 1800, 2),
-- (2, 1, 1, NULL, 0.00, 0, 1),
-- (3, 2, 0, 1, 92.00, 1500, 2);

-- ============================================
-- 8. 插入作答记录数据（可选）
-- ============================================
-- 表: t_answer_records
-- 外键依赖: session_id -> t_practice_sessions.id, user_id -> t_students.id, question_id -> t_questions.id, question_type -> t_question_types.id
-- 注意：此部分为可选数据，可根据需要启用
-- INSERT IGNORE INTO t_answer_records (id, session_id, user_id, question_id, question_type, answer_detail, score_detail, time_used) VALUES
-- (1, 1, 1, 15, 1, '{"audio_url": "https://example.com/student_answers/answer1.mp3"}', '{"score": 18.5, "max_score": 20.0}', 45),
-- (2, 1, 1, 16, 2, '{"audio_url": "https://example.com/student_answers/answer2.mp3"}', '{"score": 13.0, "max_score": 15.0}', 30);

