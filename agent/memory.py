class AgentMemory:
    def __init__(self):
        self.searched_queries = set()
        self.entity_cache = {}

    def already_searched(self, query: str) -> bool:
        return query in self.searched_queries

    def add_search(self, query: str):
        self.searched_queries.add(query)

    def cache_entity(self, name: str, data: dict):
        self.entity_cache[name] = data

    def get_entity(self, name: str):
        return self.entity_cache.get(name)
