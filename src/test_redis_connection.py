
import redis

client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)

try:
    print("PING :", client.ping())

    client.set("projet", "IoT23_BigData")
    valeur = client.get("projet")

    print("Valeur récupérée :", valeur)
    print("Connexion Redis réussie !")

except redis.RedisError as e:
    print("Erreur Redis :", e)

finally:
    client.close()
