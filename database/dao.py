from database.DB_connect import DBConnect


class DAO:
    """
    Metodi per interrogare il database rete_logistica.
    """

    @staticmethod
    def get_all_magazzini():
        conn = DBConnect.get_connection()
        if conn is None:
            return []
        risultati = []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            query = """
                SELECT id, nome, citta, superficie, capienza, attivo
                FROM magazzino
            """
            cursor.execute(query)
            for row in cursor.fetchall():
                risultati.append(row)
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
        return risultati

    @staticmethod
    def get_rotte_fino_anno(anno: int):
        conn = DBConnect.get_connection()
        if conn is None:
            return []
        risultati = []
        cursor = None
        try:
            cursor = conn.cursor(dictionary=True)
            query = """
                SELECT id, id_magazzino1, id_magazzino2, distanza, tipo_strada, durata, anno
                FROM rotta
                WHERE anno <= %s
            """
            cursor.execute(query, (anno,))
            for row in cursor.fetchall():
                risultati.append(row)
        finally:
            if cursor is not None:
                cursor.close()
            conn.close()
        return risultati