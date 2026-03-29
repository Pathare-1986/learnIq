-- Reference schema for cross-subject visualization data
CREATE TABLE IF NOT EXISTS topics (
  topic_id INT PRIMARY KEY,
  topic_code VARCHAR(20) NOT NULL,
  topic_name VARCHAR(255) NOT NULL,
  subject VARCHAR(100) NOT NULL,
  difficulty_level INT NOT NULL
);

CREATE TABLE IF NOT EXISTS topic_prerequisites (
  topic_id INT NOT NULL,
  prerequisite_topic_id INT NOT NULL,
  PRIMARY KEY (topic_id, prerequisite_topic_id)
);
