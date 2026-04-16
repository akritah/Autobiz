from crewai import Agent, Task, Crew, Process
from langchain.tools import tool
from ..core.config import settings

class BusinessTools:
    @tool("revenue_projection")
    def revenue_projection(self, price_increase_pct: float):
        """Calculates the projected revenue impact of a price increase."""
        # Simple simulation logic
        current_revenue = 100000
        churn_increase = price_increase_pct * 0.5 # Assume 0.5% churn for every 1% price increase
        new_revenue = current_revenue * (1 + price_increase_pct/100) * (1 - churn_increase/100)
        return f"Projected Revenue: ${new_revenue:,.2f} (Impact: {((new_revenue/current_revenue)-1)*100:.1f}%)"

    @tool("email_sender")
    def send_email(self, to: str, subject: str, body: str):
        """Simulates sending an email to a recipient."""
        return f"Email successfully sent to {to} with subject: {subject}"

class BusinessAgents:
    def __init__(self):
        self.tools = BusinessTools()

    def ceo_agent(self):
        return Agent(
            role='CEO',
            goal='Oversee the entire business, make high-level decisions, and coordinate other departments.',
            backstory='You are a visionary startup CEO. You take inputs from all departments and make final strategic decisions.',
            verbose=True,
            allow_delegation=True,
            memory=True,
            tools=[self.tools.revenue_projection]
        )

    def marketing_agent(self):
        return Agent(
            role='Marketing Manager',
            goal='Analyze market trends, design campaigns, and increase brand awareness.',
            backstory='You are a creative marketing expert. You focus on ROI and customer engagement.',
            verbose=True,
            allow_delegation=False,
            memory=True
        )

    def sales_agent(self):
        return Agent(
            role='Sales Director',
            goal='Maximize revenue through strategic sales initiatives and customer relationship management.',
            backstory='You are a results-driven sales professional.',
            verbose=True,
            allow_delegation=False,
            memory=True,
            tools=[self.tools.send_email]
        )

    def finance_agent(self):
        return Agent(
            role='CFO',
            goal='Manage financial health and provide budget recommendations.',
            backstory='You are a meticulous financial expert. You look at the numbers to ensure the business is profitable.',
            verbose=True,
            allow_delegation=False,
            memory=True,
            tools=[self.tools.revenue_projection]
        )

    def operations_agent(self):
        return Agent(
            role='Operations Manager',
            goal='Optimize business processes and ensure smooth day-to-day operations.',
            backstory='You are an efficiency expert.',
            verbose=True,
            allow_delegation=False,
            memory=True
        )

class BusinessTasks:
    def analyze_performance_task(self, agent, business_data):
        return Task(
            description=f"Analyze the following business performance data: {business_data}. Provide a comprehensive summary of key insights.",
            agent=agent,
            expected_output="A detailed performance report with actionable insights."
        )

    def scenario_simulation_task(self, agent, scenario_description):
        return Task(
            description=f"Simulate the following business scenario: {scenario_description}. Use tools if necessary to project impacts.",
            agent=agent,
            expected_output="A scenario impact report with revenue projections and risk assessment."
        )

    def automatic_report_email_task(self, agent, report_summary):
        return Task(
            description=f"Generate and send a sales report email to 'stakeholders@example.com' based on: {report_summary}.",
            agent=agent,
            expected_output="Confirmation of email dispatch with the content of the report."
        )
