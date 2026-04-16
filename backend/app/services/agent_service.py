from crewai import Crew, Process
from ..agents.crew import BusinessAgents, BusinessTasks
from ..memory.faiss_store import memory_system

class AgentService:
    def __init__(self):
        self.agents = BusinessAgents()
        self.tasks = BusinessTasks()

    async def run_business_analysis(self, business_data: str):
        ceo = self.agents.ceo_agent()
        finance = self.agents.finance_agent()
        context = memory_system.context_for_agent("finance_agent", business_data)
        task = self.tasks.analyze_performance_task(
            finance,
            f"{context}\n\nBusiness data: {business_data}" if context else business_data,
        )
        
        crew = Crew(agents=[ceo, finance], tasks=[task], verbose=True)
        return crew.kickoff()

    async def run_scenario_what_if(self, scenario: str):
        ceo = self.agents.ceo_agent()
        finance = self.agents.finance_agent()
        context = memory_system.context_for_agent("ceo_agent", scenario)
        task = self.tasks.scenario_simulation_task(
            ceo,
            f"{context}\n\nScenario: {scenario}" if context else scenario,
        )
        
        crew = Crew(agents=[ceo, finance], tasks=[task], verbose=True)
        return crew.kickoff()

    async def send_automatic_report(self, report_data: str):
        sales = self.agents.sales_agent()
        context = memory_system.context_for_agent("sales_agent", report_data)
        task = self.tasks.automatic_report_email_task(
            sales,
            f"{context}\n\nReport summary: {report_data}" if context else report_data,
        )
        
        crew = Crew(agents=[sales], tasks=[task], verbose=True)
        return crew.kickoff()

    async def get_action_recommendation(self, query: str):
        ceo = self.agents.ceo_agent()
        context = memory_system.context_for_agent("ceo_agent", query)
        query_with_context = f"{context}\n\nUser query: {query}" if context else query
        # Intelligent routing based on keywords
        if "price" in query.lower() or "what happens if" in query.lower():
            return await self.run_scenario_what_if(query_with_context)
        if "send" in query.lower() and "report" in query.lower():
            return await self.send_automatic_report(query_with_context)
        
        # Default analysis
        task = self.tasks.analyze_performance_task(ceo, query_with_context)
        crew = Crew(agents=[ceo], tasks=[task], verbose=True)
        return crew.kickoff()
