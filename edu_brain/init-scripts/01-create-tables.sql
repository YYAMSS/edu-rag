-- 教育知识库 RAG 系统 — MySQL 初始化脚本
-- 创建所有表（由 ingestion-service 独占写入，query-service 只读）

CREATE TABLE IF NOT EXISTS `ingestion_tasks` (
    `id`              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `task_name`       VARCHAR(255) NOT NULL,
    `created_by`      BIGINT UNSIGNED NOT NULL,
    `status`          ENUM('pending','processing','partial_success','success','failed') DEFAULT 'pending',
    `total_files`     INT DEFAULT 0,
    `success_files`   INT DEFAULT 0,
    `failed_files`    INT DEFAULT 0,
    `retry_files`     INT DEFAULT 0,
    `error_log`       JSON,
    `started_at`      DATETIME,
    `completed_at`    DATETIME,
    `created_at`      DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at`      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_status` (`status`),
    INDEX `idx_created_by` (`created_by`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `courses` (
    `id`              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `course_name`     VARCHAR(255) NOT NULL,
    `course_code`     VARCHAR(64),
    `description`     TEXT,
    `target_audience` VARCHAR(255),
    `created_at`      DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at`      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_course_code` (`course_code`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `projects` (
    `id`              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `project_name`    VARCHAR(255) NOT NULL,
    `course_id`       BIGINT UNSIGNED,
    `description`     TEXT,
    `created_at`      DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at`      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_course_id` (`course_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `documents` (
    `id`              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `task_id`         BIGINT UNSIGNED NOT NULL,
    `file_name`       VARCHAR(500) NOT NULL,
    `file_type`       ENUM('pdf','word','ppt','markdown') NOT NULL,
    `file_size`       BIGINT NOT NULL,
    `minio_path`      VARCHAR(1000) NOT NULL,
    `minio_url`       VARCHAR(1000),
    `converted_path`  VARCHAR(1000),
    `content_type`    ENUM('course_intro','doc_fragment','project_material','question') NOT NULL,
    `course_id`       BIGINT UNSIGNED,
    `project_id`      BIGINT UNSIGNED,
    `chapter_name`    VARCHAR(255),
    `question_bank_name` VARCHAR(255),
    `source_path`     VARCHAR(1000),
    `parse_status`    ENUM('pending','converting','chunking','extracting','embedding','success','failed','retrying') DEFAULT 'pending',
    `parse_error`     TEXT,
    `retry_count`     INT DEFAULT 0,
    `created_at`      DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at`      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_task_id` (`task_id`),
    INDEX `idx_file_type` (`file_type`),
    INDEX `idx_content_type` (`content_type`),
    INDEX `idx_parse_status` (`parse_status`),
    FOREIGN KEY (`task_id`) REFERENCES `ingestion_tasks`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `chunks` (
    `id`              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `document_id`     BIGINT UNSIGNED NOT NULL,
    `chunk_index`     INT NOT NULL,
    `item_name`       VARCHAR(255) NOT NULL,
    `chunk_text`      LONGTEXT NOT NULL,
    `char_start`      INT,
    `char_end`        INT,
    `milvus_id`       VARCHAR(64),
    `embedding_status` ENUM('pending','success','failed') DEFAULT 'pending',
    `created_at`      DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at`      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_document_id` (`document_id`),
    INDEX `idx_milvus_id` (`milvus_id`),
    INDEX `idx_item_name` (`item_name`),
    FULLTEXT INDEX `ft_chunk_text` (`chunk_text`) WITH PARSER ngram,
    FOREIGN KEY (`document_id`) REFERENCES `documents`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `questions` (
    `id`              BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    `document_id`     BIGINT UNSIGNED NOT NULL,
    `question_code`   VARCHAR(128) NOT NULL,
    `question_type`   ENUM('single_choice','multiple_choice','true_false','fill_blank','short_answer') NOT NULL,
    `content`         TEXT NOT NULL,
    `options`         JSON,
    `answer`          TEXT,
    `explanation`     TEXT,
    `course_id`       BIGINT UNSIGNED,
    `question_bank_name` VARCHAR(255),
    `difficulty`      TINYINT,
    `knowledge_points` JSON,
    `milvus_id`       VARCHAR(64),
    `created_at`      DATETIME DEFAULT CURRENT_TIMESTAMP,
    `updated_at`      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX `idx_question_code` (`question_code`),
    INDEX `idx_question_type` (`question_type`),
    INDEX `idx_question_bank` (`question_bank_name`),
    FULLTEXT INDEX `ft_content` (`content`) WITH PARSER ngram,
    FOREIGN KEY (`document_id`) REFERENCES `documents`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
