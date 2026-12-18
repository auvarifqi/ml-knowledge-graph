// Paste each query separately into Neo4j Browser. Change 'demo' to your snapshot.

// Which data produced each checkpoint?
MATCH (d:ResearchRecord {graph:'demo'})<-[:USES_DATASET]-(e)-[:PRODUCES]->(c)
RETURN d.id AS dataset, e.id AS experiment, c.label AS checkpoint;

// Which evaluations informed the review?
MATCH (d:ResearchRecord {graph:'demo',id:'review'})-[:SUPPORTED_BY]->(e)-[:REFERENCES]->(v)
MATCH (v)-[:REPORTS]->(r)-[:MEASURES]->(m)
RETURN d.id, v.id, m.id, r.payload ORDER BY v.id, m.id;

// Explore the research history, including superseded decisions.
MATCH p=(d:ResearchRecord {graph:'demo',entity:'Decision'})-[:SELECTS|SUPERSEDES]->()
RETURN p;
