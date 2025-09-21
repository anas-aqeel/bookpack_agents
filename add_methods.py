"""
Quick script to add missing methods to all agents.
"""

# Agent method mappings based on orchestrator calls
agent_methods = {
    "chapter_map.py": {
        "class_name": "ChapterMapAgent",
        "method": "create_chapter_map",
        "description": "Create chapter mapping and structure"
    },
    "quotes_extractor.py": {
        "class_name": "QuotesExtractorAgent", 
        "method": "extract_quotes",
        "description": "Extract quotes from book content"
    },
    "insights_synthesizer.py": {
        "class_name": "InsightsSynthesizerAgent",
        "method": "synthesize_insights", 
        "description": "Synthesize insights from book content"
    },
    "arguments_agent.py": {
        "class_name": "ArgumentsAgentAgent",
        "method": "analyze_arguments",
        "description": "Analyze arguments and counterpoints"
    },
    "conclusion_agent.py": {
        "class_name": "ConclusionAgentAgent",
        "method": "create_conclusion",
        "description": "Create conclusion section"
    },
    "rapid_review_agent.py": {
        "class_name": "RapidReviewAgentAgent", 
        "method": "create_rapid_review",
        "description": "Create rapid review section"
    },
    "validator_agent.py": {
        "class_name": "ValidatorAgentAgent",
        "method": "validate_content",
        "description": "Validate content and citations"
    },
    "pacer_agent.py": {
        "class_name": "PacerAgentAgent",
        "method": "control_pacing", 
        "description": "Control pacing and word count"
    },
    "qa_gatekeeper.py": {
        "class_name": "QaGatekeeperAgent",
        "method": "final_qa",
        "description": "Final quality assurance"
    },
    "chapter_worker.py": {
        "class_name": "SummarySwarmerAgent",
        "method": "process_chapter",
        "description": "Process individual chapter"
    },
    "formatter_exporter.py": {
        "class_name": "FormatterExporterAgent",
        "method": "export_all_formats",
        "description": "Export in all formats"
    }
}

def generate_method_code(method_name, description):
    return f'''
    async def {method_name}(self, input_data: Any) -> Dict[str, Any]:
        """"{description}."""
        self.logger.info(f"{description}")
        
        # Use the generic process method for now, but with specific logging
        result = await self.process(input_data)
        result.update({{
            "method": "{method_name}",
            "description": "{description}"
        }})
        
        return result'''

print("Generated method additions for all agents:")
print("="*60)

for agent_file, info in agent_methods.items():
    print(f"\n# {agent_file} - {info['class_name']}")
    print(generate_method_code(info['method'], info['description']))