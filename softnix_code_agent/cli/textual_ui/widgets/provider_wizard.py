from __future__ import annotations

from enum import StrEnum, auto
from typing import TYPE_CHECKING, ClassVar

from textual import events
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Container, Vertical
from textual.message import Message
from textual.widgets import Input, Static

from softnix_code_agent.cli.textual_ui.widgets.no_markup_static import NoMarkupStatic

if TYPE_CHECKING:
    from softnix_code_agent.core.config import VibeConfig


class ProviderType(StrEnum):
    SOFTNIX = auto()
    OPENAI = auto()
    CUSTOM = auto()


class WizardStep(StrEnum):
    PROVIDER_SELECTION = auto()
    API_KEY = auto()
    TESTING = auto()
    MODEL_SELECTION = auto()


PROVIDER_CONFIGS = {
    ProviderType.SOFTNIX: {
        "name": "softnix",
        "api_base": "https://genai.softnix.ai/external/openai",
        "models_endpoint": "https://genai.softnix.ai/external/openai/models",
        "api_key_env_var": "SOFTNIX_API_KEY",
    },
    ProviderType.OPENAI: {
        "name": "openai",
        "api_base": "https://api.openai.com/v1",
        "models_endpoint": "https://api.openai.com/v1/models",
        "api_key_env_var": "OPENAI_API_KEY",
    },
}


class ProviderWizard(Container):
    can_focus = True
    can_focus_children = True

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("up", "move_up", "Up", show=False),
        Binding("down", "move_down", "Down", show=False),
        Binding("escape", "cancel", "Cancel", show=False),
    ]

    class WizardCompleted(Message):
        def __init__(
            self,
            provider_name: str,
            api_base: str,
            api_key: str,
            model: str,
            api_key_env_var: str,
        ) -> None:
            super().__init__()
            self.provider_name = provider_name
            self.api_base = api_base
            self.api_key = api_key
            self.model = model
            self.api_key_env_var = api_key_env_var

    class WizardCancelled(Message):
        pass

    def __init__(self, config: VibeConfig) -> None:
        super().__init__(id="provider-wizard")
        self.config = config
        self.current_step = WizardStep.PROVIDER_SELECTION
        self.selected_index = 0

        self.provider_type: ProviderType | None = None
        self.provider_name = ""
        self.api_base = ""
        self.api_key_env_var = ""
        self.models: list[str] = []
        self.selected_model = ""
        self.api_key = ""

        self.title_widget: Static | None = None
        self.content_widgets: list[Static] = []
        self.input_widget: Input | None = None
        self.help_widget: Static | None = None

    def compose(self) -> ComposeResult:
        with Vertical(id="wizard-content"):
            self.title_widget = NoMarkupStatic("", classes="wizard-title")
            yield self.title_widget

            yield NoMarkupStatic("")

            for _ in range(5):
                widget = NoMarkupStatic("", classes="wizard-option")
                self.content_widgets.append(widget)
                yield widget

            input_w = Input(id="wizard-input", classes="wizard-input")
            input_w.display = False
            yield input_w

            yield NoMarkupStatic("")

            self.help_widget = NoMarkupStatic("", classes="wizard-help")
            yield self.help_widget

    def on_mount(self) -> None:
        try:
            self.input_widget = self.query_one("#wizard-input", Input)
        except Exception:
            pass
        self._update_display()
        self.focus()

    def _update_display(self) -> None:
        match self.current_step:
            case WizardStep.PROVIDER_SELECTION:
                self._display_provider_selection()
            case WizardStep.API_KEY:
                self._display_api_key_input()
            case WizardStep.TESTING:
                self._display_testing()
            case WizardStep.MODEL_SELECTION:
                self._display_model_selection()

    def _display_provider_selection(self) -> None:
        if self.title_widget:
            self.title_widget.update("Step 1: Select Provider")

        providers = [
            ("Softnix", "Softnix GenAI Platform"),
            ("OpenAI", "OpenAI GPT Models"),
            ("Custom", "Custom OpenAI-compatible API"),
        ]

        for i, widget in enumerate(self.content_widgets):
            if i < len(providers):
                is_selected = i == self.selected_index
                cursor = "› " if is_selected else "  "
                name, desc = providers[i]
                widget.update(f"{cursor}{name} - {desc}")
                widget.display = True
            else:
                widget.display = False

        if self.input_widget:
            self.input_widget.display = False

        if self.help_widget:
            self.help_widget.update("↑↓ navigate  Enter select  ESC cancel")



    def _display_model_selection(self) -> None:
        if self.title_widget:
            self.title_widget.update("Step 4: Select Model")

        # For Custom, let user type model name
        if self.provider_type == ProviderType.CUSTOM:
            for widget in self.content_widgets:
                widget.display = False

            if self.input_widget:
                self.input_widget.value = ""
                self.input_widget.display = True
                self.input_widget.password = False
                self.input_widget.placeholder = "Enter model name (e.g., gpt-4o)"
                self.call_after_refresh(self.input_widget.focus)

            if self.help_widget:
                self.help_widget.update("Type model name and press Enter  ESC back")
            return

        # For OpenAI, fetch models from API
        if not self.models and self.provider_type in [ProviderType.OPENAI, ProviderType.SOFTNIX]:
            for widget in self.content_widgets:
                widget.display = False

            if self.content_widgets and len(self.content_widgets) > 0:
                self.content_widgets[0].update("Loading available models...")
                self.content_widgets[0].display = True

            if self.input_widget:
                self.input_widget.display = False

            self._fetch_models()
            return

        for i, widget in enumerate(self.content_widgets):
            if i < len(self.models):
                is_selected = i == self.selected_index
                cursor = "› " if is_selected else "  "
                widget.update(f"{cursor}{self.models[i]}")
                widget.display = True
            else:
                widget.display = False

        if self.input_widget:
            self.input_widget.display = False

        if self.help_widget:
            self.help_widget.update("↑↓ navigate  Enter select  ESC back")
        self.call_after_refresh(self.focus)

    def _display_api_key_input(self) -> None:
        if self.provider_type == ProviderType.CUSTOM and not self.api_base:
            if self.title_widget:
                self.title_widget.update("Step 2a: Enter API Base URL")

            for widget in self.content_widgets:
                widget.display = False

            if self.input_widget:
                self.input_widget.value = ""
                self.input_widget.display = True
                self.input_widget.password = False
                self.input_widget.placeholder = "Enter API base URL (e.g., https://api.example.com/v1)"
                self.call_after_refresh(self.input_widget.focus)

            if self.help_widget:
                self.help_widget.update("Type URL and press Enter  ESC back")
            return

        if self.title_widget:
            provider_display = self.provider_name.capitalize() if self.provider_name else "provider"
            step = "2b" if self.provider_type == ProviderType.CUSTOM else "2"
            self.title_widget.update(f"Step {step}: Enter {provider_display} API Key")

        for widget in self.content_widgets:
            widget.display = False

        if self.input_widget:
            self.input_widget.value = ""
            self.input_widget.display = True
            self.input_widget.password = True
            if self.provider_type == ProviderType.CUSTOM:
                self.input_widget.placeholder = "Enter your API key"
            else:
                self.input_widget.placeholder = f"Enter your {self.provider_name} API key"
            self.call_after_refresh(self.input_widget.focus)

        if self.help_widget:
            self.help_widget.update("Type API key and press Enter  ESC back")

    def _display_testing(self) -> None:
        if self.title_widget:
            self.title_widget.update("Step 3: Testing Connection...")

        for widget in self.content_widgets:
            widget.display = False

        if self.content_widgets:
            self.content_widgets[0].update("Testing API key...")
            self.content_widgets[0].display = True

        if self.input_widget:
            self.input_widget.display = False

        self._test_connection()

    def _fetch_models(self) -> None:
        self.run_worker(self._fetch_models_async(), exclusive=True, group="fetch_models")

    async def _fetch_models_async(self) -> None:
        import httpx

        if not self.provider_type or self.provider_type not in PROVIDER_CONFIGS:
            self.models = ["default"]
            self.call_after_refresh(self._update_display)
            return

        config = PROVIDER_CONFIGS[self.provider_type]

        try:
            endpoint = config["models_endpoint"]
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }

            async with httpx.AsyncClient(timeout=15.0) as client:
                if self.provider_type == ProviderType.SOFTNIX:
                    response = await client.post(endpoint, headers=headers)
                    if response.status_code == 405:
                        response = await client.get(endpoint, headers=headers)
                else:
                    response = await client.get(endpoint, headers=headers)

                response.raise_for_status()
                data = response.json()

                if "data" in data:
                    self.models = [model["id"] for model in data["data"]]
                elif isinstance(data, list):
                    self.models = [model.get("id", str(model)) for model in data]
                else:
                    self.models = ["default"]

        except Exception:
            self.models = ["default"]

        if not self.models:
            self.models = ["default"]

        self.selected_index = 0
        self.call_after_refresh(self._update_display)

    def _test_connection(self) -> None:
        self.run_worker(self._test_connection_async(), exclusive=True, group="test_connection")

    async def _test_connection_async(self) -> None:
        import httpx

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                }
                
                # Try chat completions endpoint to verify API key works
                test_url = f"{self.api_base}/chat/completions"
                test_payload = {
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": "hi"}],
                    "max_tokens": 1,
                }
                
                response = await client.post(test_url, headers=headers, json=test_payload)
                
                if response.status_code == 401:
                    raise Exception("Invalid API key")
                elif response.status_code == 403:
                    raise Exception("Access denied")
                elif response.status_code >= 500:
                    # Server error but API key might be valid, continue anyway
                    pass
                elif response.status_code not in [200, 400, 404]:
                    # 400/404 might mean model not found but key is valid
                    response.raise_for_status()

            if self.content_widgets:
                self.content_widgets[0].update("✓ API key accepted!")

            self.call_after_refresh(self._go_to_model_selection)

        except httpx.HTTPStatusError as e:
            error_msg = f"HTTP {e.response.status_code}"
            if e.response.status_code == 401:
                error_msg = "Invalid API key"
            elif e.response.status_code == 403:
                error_msg = "Access denied"
            
            if self.content_widgets:
                self.content_widgets[0].update(f"✗ {error_msg}")
                self.content_widgets[1].update("Press ESC to go back and check your API key")
                self.content_widgets[1].display = True
                
        except httpx.ConnectError:
            if self.content_widgets:
                self.content_widgets[0].update("✗ Cannot connect to server")
                self.content_widgets[1].update("Press ESC to go back")
                self.content_widgets[1].display = True
                
        except Exception as e:
            if self.content_widgets:
                self.content_widgets[0].update(f"✗ Error: {e}")
                self.content_widgets[1].update("Press ESC to go back and check your API key")
                self.content_widgets[1].display = True

    def _complete_wizard(self) -> None:
        self.post_message(
            self.WizardCompleted(
                provider_name=self.provider_name,
                api_base=self.api_base,
                api_key=self.api_key,
                model=self.selected_model,
                api_key_env_var=self.api_key_env_var,
            )
        )

    def _go_to_model_selection(self) -> None:
        self.current_step = WizardStep.MODEL_SELECTION
        self.selected_index = 0
        self._update_display()

    def action_move_up(self) -> None:
        if self.current_step == WizardStep.PROVIDER_SELECTION:
            max_index = 2
            self.selected_index = (self.selected_index - 1) % (max_index + 1)
            self._update_display()
        elif self.current_step == WizardStep.MODEL_SELECTION and self.models:
            max_index = len(self.models) - 1
            self.selected_index = (self.selected_index - 1) % (max_index + 1)
            self._update_display()

    def action_move_down(self) -> None:
        if self.current_step == WizardStep.PROVIDER_SELECTION:
            max_index = 2
            self.selected_index = (self.selected_index + 1) % (max_index + 1)
            self._update_display()
        elif self.current_step == WizardStep.MODEL_SELECTION and self.models:
            max_index = len(self.models) - 1
            self.selected_index = (self.selected_index + 1) % (max_index + 1)
            self._update_display()

    def _select_provider(self) -> None:
        match self.selected_index:
            case 0:
                self.provider_type = ProviderType.SOFTNIX
            case 1:
                self.provider_type = ProviderType.OPENAI
            case 2:
                self.provider_type = ProviderType.CUSTOM

        if self.provider_type and self.provider_type in PROVIDER_CONFIGS:
            config = PROVIDER_CONFIGS[self.provider_type]
            self.provider_name = config["name"]
            self.api_base = config["api_base"]
            self.api_key_env_var = config["api_key_env_var"]
        elif self.provider_type == ProviderType.CUSTOM:
            self.provider_name = "custom"
            self.api_key_env_var = "CUSTOM_API_KEY"

        self.current_step = WizardStep.API_KEY
        self._update_display()

    def _select_model(self) -> None:
        if self.provider_type in [ProviderType.OPENAI, ProviderType.SOFTNIX] and self.models:
            self.selected_model = self.models[self.selected_index]
            self._complete_wizard()

    def action_cancel(self) -> None:
        match self.current_step:
            case WizardStep.PROVIDER_SELECTION:
                self.post_message(self.WizardCancelled())
            case WizardStep.API_KEY:
                self.current_step = WizardStep.PROVIDER_SELECTION
                self.selected_index = 0
                self._update_display()
            case WizardStep.TESTING | WizardStep.MODEL_SELECTION:
                self.current_step = WizardStep.API_KEY
                self._update_display()

    async def on_input_submitted(self, event: Input.Submitted) -> None:
        match self.current_step:
            case WizardStep.API_KEY:
                if self.provider_type == ProviderType.CUSTOM and not self.api_base:
                    self.api_base = event.value.strip()
                    if self.input_widget:
                        self.input_widget.value = ""
                    self._update_display()
                else:
                    self.api_key = event.value.strip()
                    if self.input_widget:
                        self.input_widget.value = ""
                        self.input_widget.password = False
                        self.input_widget.display = False
                    self.current_step = WizardStep.TESTING
                    self._update_display()

            case WizardStep.MODEL_SELECTION:
                # Only for Custom provider (input-based)
                if self.provider_type == ProviderType.CUSTOM:
                    self.selected_model = event.value.strip()
                    if self.input_widget:
                        self.input_widget.value = ""
                        self.input_widget.display = False
                    self._complete_wizard()

    def on_key(self, event: events.Key) -> None:
        if event.key == "enter":
            if self.current_step == WizardStep.PROVIDER_SELECTION:
                self._select_provider()
                event.stop()
            elif self.current_step == WizardStep.MODEL_SELECTION:
                # Handle Enter for list selection (OpenAI and Softnix)
                if self.provider_type in [ProviderType.OPENAI, ProviderType.SOFTNIX]:
                    self._select_model()
                    event.stop()

    def on_blur(self, event: events.Blur) -> None:
        if self.current_step not in [WizardStep.API_KEY, WizardStep.MODEL_SELECTION]:
            self.call_after_refresh(self.focus)
