from sqlalchemy.orm import Session

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

from core.prompts import STORY_PROMPT
from models.story import Story, StoryNode
from core.models import StoryLLMResponse, StoryNodeLLM

from dotenv import load_dotenv
import os

load_dotenv()


class StoryGenerator:

    @classmethod
    def _get_llm(cls):
        openai_api_key = os.getenv("OPENAI_API_KEY")
        serviceurl = os.getenv("SERVICE_URL")

        if openai_api_key and serviceurl:
            return ChatOpenAI(
                model="gpt-4o-mini",
                api_key=openai_api_key,
                base_url=serviceurl
            )

        return ChatOpenAI(model="gpt-4o-mini")

    @classmethod
    def generate_story(cls, db: Session, session_id: str, theme: str = "fantasy") -> Story:
        llm = cls._get_llm()
        parser = PydanticOutputParser(pydantic_object=StoryLLMResponse)

        prompt = ChatPromptTemplate.from_messages([
            ("system", STORY_PROMPT),
            ("human", "Create the story with this theme: {theme}\n\n{format_instructions}")
        ])

        chain = prompt | llm

        raw_response = chain.invoke({
            "theme": theme,
            "format_instructions": parser.get_format_instructions()
        })

        # Extract text
        response_text = raw_response.content if hasattr(raw_response, "content") else str(raw_response)

        # Parse structured response
        story_structure = parser.parse(response_text)

        # Save story
        story_db = Story(
            title=story_structure.title,
            session_id=session_id
        )
        db.add(story_db)
        db.flush()

        # Process nodes recursively
        root_node_data = story_structure.rootNode
        if isinstance(root_node_data, dict):
            root_node_data = StoryNodeLLM.model_validate(root_node_data)

        cls._process_story_node(
            db=db,
            story_id=story_db.id,
            node_data=root_node_data,
            is_root=True
        )

        db.commit()
        return story_db

    @classmethod
    def _process_story_node(cls, db: Session, story_id: int, node_data: StoryNodeLLM, is_root: bool = False) -> StoryNode:
        node = StoryNode(
            story_id=story_id,
            content=node_data.content,
            is_root=is_root,
            is_ending=node_data.isEnding,
            is_winning_ending=node_data.isWinningEnding,
            options=[]
        )

        db.add(node)
        db.flush()

        if not node.is_ending and node_data.options:
            options_list = []

            for option in node_data.options:
                next_node_data = option.nextNode

                if isinstance(next_node_data, dict):
                    next_node_data = StoryNodeLLM.model_validate(next_node_data)

                child_node = cls._process_story_node(
                    db=db,
                    story_id=story_id,
                    node_data=next_node_data,
                    is_root=False
                )

                options_list.append({
                    "text": option.text,
                    "node_id": child_node.id
                })

            node.options = options_list

        db.flush()
        return node
