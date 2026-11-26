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

    @tool("market_analysis")
    def market_analysis(self, segment: str):
        """Provides a brief market analysis for a given segment."""
        # Placeholder logic – in reality would use data sources.
        return f"Market analysis for '{segment}': audience size growing 8% YoY, high engagement potential."

    @tool("sales_forecast")
    def sales_forecast(self, next_quarter: int):
        """Generates a simple sales forecast for the upcoming quarter."""
        base = 50000
        forecast = base * (1 + 0.1 * next_quarter)  # 10% growth per quarter index placeholder
        return f"Projected sales for quarter {next_quarter}: ${forecast:,.2f}"

    @tool("operations_optimization")
    def operations_optimization(self, metric: str):
        """Suggests an optimization for a given operational metric."""
        suggestions = {
            "throughput": "Implement batch processing to increase throughput by 15%.",
            "latency": "Enable caching layer to reduce average latency by 40ms.",
            "cost": "Review resource allocation and downsize idle instances to cut costs 12%.",
        }
        return suggestions.get(metric.lower(), "No specific recommendation available.")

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
            memory=True,
            tools=[self.tools.market_analysis]
        )

    def sales_agent(self):
        return Agent(
            role='Sales Director',
            goal='Maximize revenue through strategic sales initiatives and customer relationship management.',
            backstory='You are a results-driven sales professional.',
            verbose=True,
            allow_delegation=False,
            memory=True,
            tools=[self.tools.sales_forecast]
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
            memory=True,
            tools=[self.tools.operations_optimization]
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
