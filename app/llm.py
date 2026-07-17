from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace
from app.config import get_secret

ch = HuggingFaceEndpoint(
    repo_id="Qwen/Qwen2.5-7B-Instruct",
    huggingfacehub_api_token=get_secret("HUGGINGFACEHUB_API_TOKEN"),
    task="text-generation",
    max_new_tokens=1000,
    temperature=0.7,
)
llm = ChatHuggingFace(llm=ch)