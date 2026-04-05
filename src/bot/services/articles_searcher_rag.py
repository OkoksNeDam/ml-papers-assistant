import json
from typing import Dict, List

import ollama

from src.config.config_schema import Config
from src.core.search.interfaces import IResultAggregator, IChunkSearcher
from src.utils.setup_logging import setup_logging

logger = setup_logging(__name__)


class ArticlesSearcherRAG:
    def __init__(self,
                 user_query: str,
                 aggregator: IResultAggregator,
                 chunk_searcher: IChunkSearcher,
                 config: Config):
        self.user_query = user_query
        self.aggregator = aggregator
        self.chunk_searcher = chunk_searcher
        self.config = config

    def run(self):
        ollama_prompt = self.__construct_llm_query()
        ollama_response = self.__get_ollama_response(ollama_prompt)
        queries_for_search = self.__create_queries_for_search(ollama_response)
        logger.info(f"queries for search: {queries_for_search}")
        search_results = self.__search_similar(query_chunks=queries_for_search)
        logger.info(f"search results: {search_results}")
        if not search_results:
            return "Didn't find any results"
        formatted_response = self.__construct_llm_found_articles_response(search_results)
        return formatted_response

    def __construct_llm_query(self) -> str:
        return f"""
               You are an expert in finding scientific articles in the field of AI/ML.
        
               User query: "{self.user_query}"
        
               Generate an advanced search query in JSON format:
               {{
                   "main_topic": "main topic in English",
                   "synonyms": ["synonyms in English"],
                   "implementations": ["specific implementations/libraries"],
                   "related_concepts": ["related concepts"],
                   "domain": "subject area (if specified)",
               }}
               As a response, send only JSON, nothing else, this is important
               """

    def __construct_llm_found_articles_response(self, search_results):
        prompt = f"""
                  Imagine you're formatting text. You've received a list of dictionaries containing article information.
                  Your task is to display it beautifully. You need to number each article and display
                  the following information: article title (the title field), article URL (the article_id field),
                  authors (the authors field), and publication date (the date field).
                  You don't need to add any text of your own; just format this text beautifully: {search_results}
                  Don't add any symbols like *, because it will be output as plain text, not HTML, for example. Also,
                  I'll remind you again of a very important point: don't add anything of your own; the only thing you
                  need to output is what I asked you to.
                  """

        response = ollama.chat(model='llama3', messages=[{'role': 'user', 'content': prompt}])

        return response.message.content

    def __get_ollama_response(self, prompt):
        response = ollama.chat(model='llama3', messages=[{'role': 'user', 'content': prompt}])
        logger.info(f"ollama response: {response.message.content}")
        response_json = None
        try:
            response_json = json.loads(response.message.content)
        except Exception as e:
            logger.error(f"Error while parsing ollama response to json: {e}")
        return response_json

    def __create_queries_for_search(self, ollama_response: Dict):
        queries = []

        main_topic: str = ollama_response.get('main_topic', '')
        domain: str = ollama_response.get('domain', '')
        synonyms: List[str] = ollama_response.get('synonyms', [])
        implementations: List[str] = ollama_response.get('implementations', [])
        related_concepts: List[str] = ollama_response.get('related_concepts', [])

        for synonym in synonyms:
            queries += [main_topic + " " + synonym + " " + domain]

        for implementation in implementations:
            queries += [main_topic + " " + implementation + " " + domain]

        for concepts in related_concepts:
            queries += [main_topic + " " + concepts + " " + domain]

        return queries

    def __search_similar(self, query_chunks: List[str], ):
        all_results = []

        for chunk_idx, chunk in enumerate(query_chunks):
            similar_chunks = self.chunk_searcher.search_by_text(
                text=chunk,
                limit=self.config.search.default_limit,
                threshold=self.config.search.score_threshold
            )

            if not similar_chunks:
                continue

            for result in similar_chunks:
                result["query_chunk_index"] = chunk_idx

            all_results.extend(similar_chunks)

        aggregated = self.aggregator.aggregate(
            query_chunks_count=len(query_chunks),
            search_results=all_results
        )

        return aggregated[:self.config.search.default_limit]

