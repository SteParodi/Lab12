import networkx as nx
from database.dao import DAO

FATTORI_STRADA = {
    "autostrada": 1.0,
    "statale": 1.5,
    "sterrata": 2.0,
}


class Model:
    def __init__(self):
        self.G = nx.Graph()
        self.magazzini = {}
        self.ultima_soglia = None

    def build_weighted_graph(self, year: int):
        """
        Costruisce il grafo non orientato e pesato con le rotte fino all'anno indicato.
        Peso arco = distanza * fattore_strada.
        """
        self.G = nx.Graph()
        self.magazzini = {}

        tutti_magazzini = DAO.get_all_magazzini()
        magazzini_by_id = {m["id"]: m for m in tutti_magazzini}

        rotte = DAO.get_rotte_fino_anno(year)

        for r in rotte:
            id1 = r["id_magazzino1"]
            id2 = r["id_magazzino2"]
            distanza = float(r["distanza"])
            tipo = (r["tipo_strada"] or "").strip().lower()
            fattore = FATTORI_STRADA.get(tipo, 1.0)
            peso = distanza * fattore

            if id1 not in self.magazzini and id1 in magazzini_by_id:
                self.magazzini[id1] = magazzini_by_id[id1]
                self.G.add_node(id1)

            if id2 not in self.magazzini and id2 in magazzini_by_id:
                self.magazzini[id2] = magazzini_by_id[id2]
                self.G.add_node(id2)

            if id1 in self.G and id2 in self.G:
                if self.G.has_edge(id1, id2):
                    if peso < self.G[id1][id2]["weight"]:
                        self.G[id1][id2]["weight"] = peso
                        self.G[id1][id2]["tipo_strada"] = tipo
                        self.G[id1][id2]["distanza"] = distanza
                else:
                    self.G.add_edge(
                        id1,
                        id2,
                        weight=peso,
                        tipo_strada=tipo,
                        distanza=distanza,
                    )

    def get_nodes(self):
        return list(self.G.nodes())

    def get_label_magazzino(self, node_id):
        m = self.magazzini.get(node_id)
        if not m:
            return str(node_id)
        return f"{m['id']} - {m['nome']} ({m['citta']})"

    def get_edges_weight_min_max(self):
        """
        Restituisce (min_peso, max_peso) degli archi nel grafo, oppure (None, None) se vuoto.
        """
        if self.G.number_of_edges() == 0:
            return None, None
        pesi = [dati["weight"] for _, _, dati in self.G.edges(data=True)]
        return min(pesi), max(pesi)

    def count_edges_by_threshold(self, soglia):
        """
        Conta gli archi con peso < soglia e > soglia.
        """
        self.ultima_soglia = float(soglia)
        minori = 0
        maggiori = 0
        for _, _, dati in self.G.edges(data=True):
            w = dati["weight"]
            if w < self.ultima_soglia:
                minori += 1
            elif w > self.ultima_soglia:
                maggiori += 1
        return minori, maggiori

    def _filtered_subgraph_above_threshold(self, soglia: float) -> nx.Graph:
        sub = nx.Graph()
        sub.add_nodes_from(self.G.nodes(data=True))
        for u, v, dati in self.G.edges(data=True):
            if dati["weight"] > soglia:
                sub.add_edge(u, v, **dati)
        return sub

    def get_shortest_path_networkx(self, start, end, soglia: float):
        """
        Cammino minimo (somma pesi minima) tra start e end usando solo archi con peso > soglia
        e con almeno 2 archi (almeno 3 nodi).
        Restituisce una lista di tuple (u, v, weight) oppure [].
        """
        if start not in self.G or end not in self.G or start == end:
            return []

        sub = self._filtered_subgraph_above_threshold(soglia)
        if start not in sub or end not in sub:
            return []

        miglior_cammino_nodi = None
        miglior_peso = float("inf")

        for path in nx.all_simple_paths(sub, source=start, target=end):
            if len(path) - 1 < 2:
                continue
            peso_tot = sum(sub[path[i]][path[i + 1]]["weight"] for i in range(len(path) - 1))
            if peso_tot < miglior_peso:
                miglior_peso = peso_tot
                miglior_cammino_nodi = path

        if not miglior_cammino_nodi:
            return []

        archi = []
        for i in range(len(miglior_cammino_nodi) - 1):
            u = miglior_cammino_nodi[i]
            v = miglior_cammino_nodi[i + 1]
            archi.append((u, v, sub[u][v]["weight"]))
        return archi

    def get_shortest_path_recursive(self, start, end, soglia: float):
        """
        Algoritmo ricorsivo (DFS con backtracking e pruning) per il cammino minimo
        tra start e end con archi di peso > soglia e almeno 2 archi.
        Restituisce una lista di tuple (u, v, weight) oppure [].
        """
        if start not in self.G or end not in self.G or start == end:
            return []

        migliore_sequenza_archi = []
        migliore_peso = [float("inf")]

        def dfs(nodo_corrente, visitati, archi_correnti, peso_corrente):
            if peso_corrente >= migliore_peso[0]:
                return

            if nodo_corrente == end:
                if len(archi_correnti) >= 2 and peso_corrente < migliore_peso[0]:
                    migliore_peso[0] = peso_corrente
                    migliore_sequenza_archi.clear()
                    migliore_sequenza_archi.extend(archi_correnti)
                return

            for vicino in self.G.neighbors(nodo_corrente):
                if vicino in visitati:
                    continue
                w = self.G[nodo_corrente][vicino]["weight"]
                if w > soglia:
                    visitati.add(vicino)
                    archi_correnti.append((nodo_corrente, vicino, w))
                    dfs(vicino, visitati, archi_correnti, peso_corrente + w)
                    archi_correnti.pop()
                    visitati.remove(vicino)

        dfs(start, {start}, [], 0.0)
        return migliore_sequenza_archi