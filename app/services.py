"""Dependency wiring for the Streamlit app (built once per process; tests patch `build_services`)."""
from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Any

import psycopg
import streamlit as st

from ingestion.config import connect
from rag.llm import Generator, OpenAIChat
from retrieval.embed import Embedder, OpenAIEmbedder
from retrieval.vector_store import get_collection


@dataclass
class AppServices:
    connect_fn: Callable[[], AbstractContextManager[psycopg.Connection]]
    embedder: Embedder
    collection: Any
    generator: Generator


def build_services() -> AppServices:
    embedder = OpenAIEmbedder()
    return AppServices(connect, embedder, get_collection(embedder.model), OpenAIChat())


@st.cache_resource(show_spinner="Loading models and index...")
def get_services() -> AppServices:
    return build_services()
