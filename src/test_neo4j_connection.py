from neo4j import GraphDatabase

URI = "bolt://localhost:7687"
USERNAME = "neo4j"
PASSWORD = "MonMotDePasse123"

driver = GraphDatabase.driver(
    URI,
    auth=(USERNAME, PASSWORD)
)

try:
    driver.verify_connectivity()
    print("Connexion à Neo4j réussie !")

    with driver.session() as session:
        result = session.run(
            "RETURN 'IoT23_BigData' AS projet, datetime() AS date"
        )
        print(result.single().data())

except Exception as e:
    print("Erreur de connexion :", e)

finally:
    driver.close()