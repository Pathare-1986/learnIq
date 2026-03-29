-- Basic query: topic graph
SELECT t.topic_code, t.topic_name, t.subject, p.prerequisite_topic_id
FROM topics t
LEFT JOIN topic_prerequisites p ON p.topic_id = t.topic_id
ORDER BY t.topic_id;
