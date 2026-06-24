import mysql.connector

def get_connection():
    return mysql.connector.connect(
        host="reseau.proxy.rlwy.net",
        user="root",
        password="tkZqUIInaysYnBPfRuAgEkjJsDrDFHpI",
        database="railway",
        port=19013
    )