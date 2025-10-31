"""
Production-grade Streamlit UI with real-time monitoring and controls.
"""
import streamlit as st
import asyncio
import logging
from datetime import datetime
from core.agent import NexusAgent
from config.settings import settings
import pyautogui
import json


# Configure logging
logging.basicConfig(
    level=settings.log_level,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(settings.log_file),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# Page configuration
st.set_page_config(
    page_title="Nexus - Autonomous GUI Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #667eea;
    }
    .step-container {
        border: 1px solid #e0e0e0;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 0.5rem 0;
        background: white;
    }
    .success-badge {
        background: #28a745;
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.8rem;
    }
    .error-badge {
        background: #dc3545;
        color: white;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.8rem;
    }
    .warning-badge {
        background: #ffc107;
        color: black;
        padding: 0.25rem 0.5rem;
        border-radius: 0.25rem;
        font-size: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if 'agent' not in st.session_state:
    st.session_state.agent = None
if 'is_running' not in st.session_state:
    st.session_state.is_running = False
if 'execution_log' not in st.session_state:
    st.session_state.execution_log = []
if 'metrics' not in st.session_state:
    st.session_state.metrics = {}


def display_header():
    """Display main header."""
    st.markdown('<h1 class="main-header">🤖 Nexus Agent</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p style="text-align: center; color: #666; font-size: 1.1rem;">',
        unsafe_allow_html=True
    )
    st.markdown("Autonomous GUI Agent powered by Vision-Language Models</p>", unsafe_allow_html=True)


def display_sidebar():
    """Display configuration sidebar."""
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Model settings
        st.subheader("Model Settings")
        model_name = st.selectbox(
            "Model",
            ["llava:7b", "llava:13b", "bakllava", "llava-phi3"],
            index=0,
            help="Select the vision-language model to use"
        )
        
        ollama_url = st.text_input(
            "Ollama URL",
            value=settings.ollama_url,
            help="URL of the Ollama server"
        )
        
        # Agent settings
        st.subheader("Agent Settings")
        max_steps = st.slider(
            "Max Steps",
            min_value=5,
            max_value=50,
            value=settings.max_steps,
            help="Maximum number of actions the agent can take"
        )
        
        enable_guardrails = st.checkbox(
            "Enable Guardrails",
            value=settings.enable_guardrails,
            help="Enable safety checks for agent actions"
        )
        
        enable_memory = st.checkbox(
            "Enable Memory",
            value=settings.enable_memory,
            help="Enable context memory for multi-step reasoning"
        )
        
        # Screen info
        st.subheader("📺 Screen Info")
        screen_width, screen_height = pyautogui.size()
        st.info(f"Resolution: {screen_width}x{screen_height}")
        st.warning("⚠️ Move mouse to top-left corner to emergency stop!")
        
        # System status
        st.subheader("🔌 System Status")
        try:
            import httpx
            response = httpx.get(f"{ollama_url}/api/tags", timeout=2)
            if response.status_code == 200:
                st.success("✅ Ollama Connected")
                models = response.json().get("models", [])
                st.info(f"Available models: {len(models)}")
            else:
                st.error("❌ Ollama Error")
        except Exception as e:
            st.error(f"❌ Ollama Offline: {str(e)[:50]}")
        
        return {
            "model_name": model_name,
            "ollama_url": ollama_url,
            "max_steps": max_steps,
            "enable_guardrails": enable_guardrails,
            "enable_memory": enable_memory
        }


async def run_agent_async(objective: str, config: dict):
    """Run agent with async loop."""
    try:
        # Create agent instance
        agent = NexusAgent(
            objective=objective,
            model_name=config["model_name"],
            ollama_url=config["ollama_url"],
            enable_guardrails=config["enable_guardrails"],
            enable_memory=config["enable_memory"]
        )
        
        st.session_state.agent = agent
        st.session_state.is_running = True
        st.session_state.execution_log = []
        
        # Create display containers
        status_container = st.empty()
        log_container = st.container()
        metrics_container = st.empty()
        
        # Run agent
        async for update in agent.run(max_steps=config["max_steps"]):
            # Update status
            status = update.get("status", "unknown")
            step = update.get("step", 0)
            
            if status == "capturing":
                status_container.info(f"📸 Step {step}: Capturing screen...")
            
            elif status == "thinking":
                status_container.info(f"🧠 Step {step}: Analyzing and planning...")
            
            elif status == "acting":
                action = update.get("action", "unknown")
                reasoning = update.get("reasoning", "")
                status_container.warning(
                    f"⚡ Step {step}: Executing **{action}**\n\n"
                    f"*Reasoning:* {reasoning[:200]}..."
                )
            
            elif status == "completed":
                action = update.get("action", "unknown")
                success = update.get("success", False)
                duration = update.get("duration", 0)
                
                badge = "success-badge" if success else "error-badge"
                icon = "✅" if success else "❌"
                
                with log_container:
                    st.markdown(
                        f'<div class="step-container">'
                        f'<span class="{badge}">{icon} Step {step}</span> '
                        f'<strong>{action}</strong> - {duration}s'
                        f'</div>',
                        unsafe_allow_html=True
                    )
                
                st.session_state.execution_log.append(update)
                st.session_state.metrics = update.get("metrics", {})
            
            elif status == "warning":
                risk_level = update.get("risk_level", "unknown")
                with log_container:
                    st.warning(f"⚠️ Step {step}: Elevated risk - {risk_level}")
            
            elif status == "blocked":
                reason = update.get("reason", "Unknown")
                with log_container:
                    st.error(f"🚫 Step {step}: Action blocked - {reason}")
                st.session_state.execution_log.append(update)
            
            elif status == "error":
                error = update.get("error", "Unknown error")
                status_container.error(f"❌ Error at step {step}: {error}")
                st.session_state.execution_log.append(update)
                break
            
            elif status == "finished":
                summary = update.get("summary", "Task completed")
                status_container.success(f"🎉 Task Completed!\n\n{summary}")
                st.session_state.metrics = update.get("metrics", {})
                st.balloons()
                break
            
            elif status == "max_steps_reached":
                status_container.warning(f"⏱️ Maximum steps ({config['max_steps']}) reached")
                st.session_state.metrics = update.get("metrics", {})
                break
            
            # Update metrics display
            if st.session_state.metrics:
                with metrics_container:
                    display_metrics(st.session_state.metrics)
            
            # Small delay for UI updates
            await asyncio.sleep(0.1)
    
    except pyautogui.FailSafeException:
        st.error("🛑 Emergency stop triggered! Mouse moved to corner.")
        logger.info("Emergency stop activated")
    
    except Exception as e:
        st.error(f"💥 Fatal error: {str(e)}")
        logger.exception("Fatal error in agent execution")
    
    finally:
        st.session_state.is_running = False
        if st.session_state.agent:
            st.session_state.agent.stop()


def run_agent_loop(objective: str, config: dict):
    """Wrapper to run async agent in Streamlit."""
    asyncio.run(run_agent_async(objective, config))


def display_metrics(metrics: dict):
    """Display performance metrics."""
    st.subheader("📊 Performance Metrics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric(
            "Total Actions",
            metrics.get("total_actions", 0)
        )
    
    with col2:
        success_rate = metrics.get("success_rate", 0) * 100
        st.metric(
            "Success Rate",
            f"{success_rate:.1f}%"
        )
    
    with col3:
        st.metric(
            "Steps Completed",
            metrics.get("total_steps", 0)
        )
    
    with col4:
        duration = metrics.get("total_duration", 0)
        st.metric(
            "Duration",
            f"{duration:.1f}s"
        )
    
    # Action breakdown
    action_counts = metrics.get("action_counts", {})
    if action_counts:
        st.subheader("Action Breakdown")
        cols = st.columns(len(action_counts))
        for idx, (action, count) in enumerate(action_counts.items()):
            with cols[idx]:
                st.metric(action.capitalize(), count)


def main():
    """Main application."""
    display_header()
    
    # Sidebar configuration
    config = display_sidebar()
    
    # Main content
    st.header("🎯 Task Configuration")
    
    # Objective input
    objective = st.text_area(
        "What would you like Nexus to do?",
        placeholder="Example: Open a browser, search for 'weather in London', and save the temperature to a text file",
        height=100,
        help="Describe your task in natural language"
    )
    
    # Example objectives
    with st.expander("📝 Example Objectives"):
        st.markdown("""
        - **Web Research**: "Open Chrome, search for 'latest AI news', and summarize the top 3 headlines"
        - **File Management**: "Create a new folder called 'Reports' and move all PDF files from Downloads to it"
        - **Data Entry**: "Open Excel, create a new sheet, and add column headers: Name, Email, Phone"
        - **System Tasks**: "Open System Settings and check the current display resolution"
        - **Automation**: "Open calculator and compute 1234 × 5678, then save result to notepad"
        """)
    
    # Control buttons
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        start_button = st.button(
            "🚀 Start Agent",
            disabled=st.session_state.is_running or not objective,
            use_container_width=True,
            type="primary"
        )
    
    with col2:
        stop_button = st.button(
            "🛑 Stop",
            disabled=not st.session_state.is_running,
            use_container_width=True
        )
    
    with col3:
        clear_button = st.button(
            "🗑️ Clear Log",
            use_container_width=True
        )
    
    # Handle buttons
    if start_button and objective:
        st.divider()
        st.header("🔄 Execution Log")
        run_agent_loop(objective, config)
    
    if stop_button:
        if st.session_state.agent:
            st.session_state.agent.stop()
        st.session_state.is_running = False
        st.warning("Agent stopped by user")
    
    if clear_button:
        st.session_state.execution_log = []
        st.session_state.metrics = {}
        st.rerun()
    
    # Display previous execution log
    if st.session_state.execution_log:
        st.divider()
        st.header("📜 Execution History")
        
        for idx, log_entry in enumerate(reversed(st.session_state.execution_log)):
            with st.expander(
                f"Step {log_entry.get('step', idx)} - {log_entry.get('action', 'unknown')}",
                expanded=idx == 0
            ):
                st.json(log_entry)
        
        # Download log
        log_json = json.dumps(st.session_state.execution_log, indent=2)
        st.download_button(
            "📥 Download Execution Log",
            data=log_json,
            file_name=f"nexus_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
            mime="application/json"
        )
    
    # Display metrics
    if st.session_state.metrics:
        st.divider()
        display_metrics(st.session_state.metrics)
    
    # Footer
    st.divider()
    st.markdown(
        '<p style="text-align: center; color: #999; font-size: 0.9rem;">'
        'Nexus Agent v1.0 | Built with Streamlit & Ollama | '
        '<a href="https://github.com/Zayaan3019/nexus-agent" target="_blank">GitHub</a>'
        '</p>',
        unsafe_allow_html=True
    )


if __name__ == "__main__":
    main()
