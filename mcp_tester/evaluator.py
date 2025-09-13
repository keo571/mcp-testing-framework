"""
Tool Selection Evaluation Framework.

This module provides comprehensive evaluation of tool selection accuracy
through batch testing and detailed reporting.
"""

import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .client import MCPTestClient, ServerConfig
from .tool_selector import ToolSelector, ToolSelection

logger = logging.getLogger(__name__)


@dataclass
class TestCase:
    """A single tool selection test case."""
    query: str
    expected_tool: str
    expected_params: Dict[str, Any]
    category: str = "general"
    description: str = ""


@dataclass
class TestResult:
    """Result of a single tool selection test."""
    test_case: TestCase
    actual_selection: ToolSelection
    tool_correct: bool
    params_correct: bool
    required_params_correct: bool
    optional_params_correct: bool
    overall_correct: bool
    execution_time_ms: float
    error: Optional[str] = None


@dataclass
class EvaluationSummary:
    """Summary of evaluation results."""
    total_tests: int
    tool_selection_accuracy: float
    parameter_accuracy: float
    required_params_accuracy: float
    optional_params_accuracy: float
    overall_accuracy: float
    average_confidence: float
    execution_time_ms: float
    category_results: Dict[str, Dict[str, Any]]


class ToolSelectionEvaluator:
    """
    Evaluates tool selection accuracy through comprehensive batch testing.
    
    This evaluator simulates how AI assistants should select tools for
    various user queries and measures the accuracy of those decisions.
    """
    
    def __init__(self, server_config: ServerConfig, llm_type: str = "gemini"):
        self.server_config = server_config
        self.client = MCPTestClient(server_config)
        self.tool_selector = ToolSelector(llm_type)
        self.results: List[TestResult] = []
    
    async def evaluate(self, test_cases: List[TestCase]) -> EvaluationSummary:
        """
        Run comprehensive tool selection evaluation.
        
        Args:
            test_cases: List of test cases to evaluate
            
        Returns:
            EvaluationSummary with detailed results
        """
        logger.info(f"Starting tool selection evaluation with {len(test_cases)} test cases")
        start_time = time.time()
        
        try:
            # Connect to MCP server
            if not await self.client.connect():
                raise Exception("Failed to connect to MCP server")
            
            # Run all test cases
            self.results = []
            for i, test_case in enumerate(test_cases, 1):
                logger.info(f"Running test {i}/{len(test_cases)}: {test_case.query[:50]}...")
                
                result = await self._run_single_test(test_case)
                self.results.append(result)
                
                # Log result
                status = "✅" if result.overall_correct else "❌"
                logger.info(f"  {status} {result.actual_selection.tool_name}")
                
                if result.error:
                    logger.error(f"  Error: {result.error}")
            
            # Generate summary
            summary = self._generate_summary(time.time() - start_time)
            
            logger.info(f"Evaluation complete: {summary.overall_accuracy:.1%} accuracy")
            return summary
            
        finally:
            await self.client.disconnect()
    
    async def _run_single_test(self, test_case: TestCase) -> TestResult:
        """Run a single test case and return result."""
        test_start = time.time()
        error = None
        
        try:
            # Get available tools
            available_tools = self.client.get_tools()
            
            # Make tool selection
            actual_selection = await self.tool_selector.select_tool(
                test_case.query, 
                available_tools
            )
            
            # Evaluate correctness
            tool_correct = actual_selection.tool_name == test_case.expected_tool
            params_correct, required_params_correct, optional_params_correct = self._compare_parameters(
                actual_selection.parameters,
                test_case.expected_params,
                test_case.expected_tool
            )
            overall_correct = tool_correct and params_correct
            
        except Exception as e:
            error = str(e)
            logger.error(f"Test failed: {error}")
            
            # Create dummy selection for error case
            actual_selection = ToolSelection(
                tool_name="error",
                parameters={},
                confidence=0.0,
                reasoning=f"Error: {error}"
            )
            tool_correct = False
            params_correct = False
            required_params_correct = False
            optional_params_correct = False
            overall_correct = False
        
        execution_time = (time.time() - test_start) * 1000
        
        return TestResult(
            test_case=test_case,
            actual_selection=actual_selection,
            tool_correct=tool_correct,
            params_correct=params_correct,
            required_params_correct=required_params_correct,
            optional_params_correct=optional_params_correct,
            overall_correct=overall_correct,
            execution_time_ms=execution_time,
            error=error
        )
    
    def _compare_parameters(
        self,
        actual_params: Dict[str, Any],
        expected_params: Dict[str, Any],
        tool_name: str
    ) -> tuple[bool, bool, bool]:
        """
        Compare actual and expected parameters for correctness.

        Note: Query parameters are excluded from comparison as they are passthroughs
        to the tool and will be interpreted by the tool itself.

        Returns:
            tuple[bool, bool, bool]: (overall_correct, required_correct, optional_correct)
        """

        # Get tool schema information
        tool_info = self.client.get_tool_info(tool_name)
        required_params = tool_info.required_params if tool_info else []

        # Filter out query parameters - these are passthroughs and shouldn't be evaluated
        query_param_names = {'query', 'sql_query', 'search_query', 'prompt', 'question'}

        filtered_expected = {k: v for k, v in expected_params.items() if k not in query_param_names}
        filtered_actual = {k: v for k, v in actual_params.items() if k not in query_param_names}

        # If no non-query parameters expected, any parameters are acceptable
        if not filtered_expected:
            return True, True, True

        # Separate filtered params into required and optional based on tool schema
        required_expected = {}
        optional_expected = {}

        for key, value in filtered_expected.items():
            if key in required_params:
                required_expected[key] = value
            else:
                optional_expected[key] = value

        # Check required parameters (excluding query params)
        required_correct = self._check_parameter_subset(filtered_actual, required_expected)

        # Check optional parameters (these are allowed to be missing)
        optional_correct = self._check_optional_parameters(filtered_actual, optional_expected)

        # Overall correctness requires both required and optional params to be correct
        overall_correct = required_correct and optional_correct

        return overall_correct, required_correct, optional_correct

    def _check_parameter_subset(
        self,
        actual_params: Dict[str, Any],
        expected_params: Dict[str, Any]
    ) -> bool:
        """Check that all expected parameters are present with correct values."""

        for key, expected_value in expected_params.items():
            if key not in actual_params:
                return False

            actual_value = actual_params[key]

            # Handle different value types
            if isinstance(expected_value, bool) and isinstance(actual_value, bool):
                if actual_value != expected_value:
                    return False
            elif isinstance(expected_value, str) and isinstance(actual_value, str):
                # For strings, allow flexible matching - check if key terms overlap
                expected_words = set(expected_value.lower().split())
                actual_words = set(actual_value.lower().split())

                # If most key words from expected are in actual, consider it a match
                # Remove common words that don't add semantic meaning
                stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'show', 'me', 'get', 'give'}
                expected_key_words = expected_words - stop_words
                actual_key_words = actual_words - stop_words

                if expected_key_words:
                    # At least 60% of key words should overlap, or check substring containment
                    overlap_ratio = len(expected_key_words & actual_key_words) / len(expected_key_words)
                    substring_match = expected_value.lower() in actual_value.lower() or actual_value.lower() in expected_value.lower()

                    if overlap_ratio < 0.6 and not substring_match:
                        return False
                else:
                    # Fallback to substring matching if no key words
                    if expected_value.lower() not in actual_value.lower() and actual_value.lower() not in expected_value.lower():
                        return False
            elif isinstance(expected_value, list) and isinstance(actual_value, list):
                # For lists, check if they contain the same elements
                if set(str(x).lower() for x in expected_value) != set(str(x).lower() for x in actual_value):
                    return False
            else:
                if actual_value != expected_value:
                    return False

        return True

    def _check_optional_parameters(
        self,
        actual_params: Dict[str, Any],
        optional_expected: Dict[str, Any]
    ) -> bool:
        """
        Check optional parameters. These are allowed to be missing,
        but if present, they must have correct values.
        """

        for key, expected_value in optional_expected.items():
            if key in actual_params:
                actual_value = actual_params[key]

                # Same value checking logic as required params
                if isinstance(expected_value, bool) and isinstance(actual_value, bool):
                    if actual_value != expected_value:
                        return False
                elif isinstance(expected_value, str) and isinstance(actual_value, str):
                    # Use same flexible string matching as required parameters
                    expected_words = set(expected_value.lower().split())
                    actual_words = set(actual_value.lower().split())

                    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'show', 'me', 'get', 'give'}
                    expected_key_words = expected_words - stop_words
                    actual_key_words = actual_words - stop_words

                    if expected_key_words:
                        overlap_ratio = len(expected_key_words & actual_key_words) / len(expected_key_words)
                        substring_match = expected_value.lower() in actual_value.lower() or actual_value.lower() in expected_value.lower()

                        if overlap_ratio < 0.6 and not substring_match:
                            return False
                    else:
                        if expected_value.lower() not in actual_value.lower() and actual_value.lower() not in expected_value.lower():
                            return False
                elif isinstance(expected_value, list) and isinstance(actual_value, list):
                    if set(str(x).lower() for x in expected_value) != set(str(x).lower() for x in actual_value):
                        return False
                else:
                    if actual_value != expected_value:
                        return False

        return True
    
    def _generate_summary(self, total_time_s: float) -> EvaluationSummary:
        """Generate evaluation summary from results."""
        if not self.results:
            return EvaluationSummary(
                total_tests=0,
                tool_selection_accuracy=0.0,
                parameter_accuracy=0.0,
                required_params_accuracy=0.0,
                optional_params_accuracy=0.0,
                overall_accuracy=0.0,
                average_confidence=0.0,
                execution_time_ms=total_time_s * 1000,
                category_results={}
            )
        
        # Calculate overall metrics
        tool_correct_count = sum(1 for r in self.results if r.tool_correct)
        params_correct_count = sum(1 for r in self.results if r.params_correct)
        required_params_correct_count = sum(1 for r in self.results if r.required_params_correct)
        optional_params_correct_count = sum(1 for r in self.results if r.optional_params_correct)
        overall_correct_count = sum(1 for r in self.results if r.overall_correct)

        total_tests = len(self.results)
        tool_selection_accuracy = tool_correct_count / total_tests
        parameter_accuracy = params_correct_count / total_tests
        required_params_accuracy = required_params_correct_count / total_tests
        optional_params_accuracy = optional_params_correct_count / total_tests
        overall_accuracy = overall_correct_count / total_tests
        
        # Calculate average confidence (excluding error cases)
        valid_results = [r for r in self.results if not r.error]
        average_confidence = (
            sum(r.actual_selection.confidence for r in valid_results) / len(valid_results)
            if valid_results else 0.0
        )
        
        # Calculate category-specific results
        category_results = {}
        categories = set(r.test_case.category for r in self.results)
        
        for category in categories:
            category_tests = [r for r in self.results if r.test_case.category == category]
            category_correct = sum(1 for r in category_tests if r.overall_correct)
            
            category_results[category] = {
                "total": len(category_tests),
                "correct": category_correct,
                "accuracy": category_correct / len(category_tests) if category_tests else 0.0,
                "average_confidence": (
                    sum(r.actual_selection.confidence for r in category_tests if not r.error) /
                    len([r for r in category_tests if not r.error])
                    if [r for r in category_tests if not r.error] else 0.0
                )
            }
        
        return EvaluationSummary(
            total_tests=total_tests,
            tool_selection_accuracy=tool_selection_accuracy,
            parameter_accuracy=parameter_accuracy,
            required_params_accuracy=required_params_accuracy,
            optional_params_accuracy=optional_params_accuracy,
            overall_accuracy=overall_accuracy,
            average_confidence=average_confidence,
            execution_time_ms=total_time_s * 1000,
            category_results=category_results
        )
    
    def generate_detailed_report(self, output_path: Optional[Path] = None) -> str:
        """Generate detailed HTML report of evaluation results."""
        if not self.results:
            return "No results to report."
        
        # Calculate total time from individual test results
        total_time_ms = sum(r.execution_time_ms for r in self.results)
        summary = self._generate_summary(total_time_ms / 1000)  # Convert to seconds
        
        # Generate HTML report
        html_rows = []
        for result in self.results:
            status_color = "#d4edda" if result.overall_correct else "#f8d7da"
            tool_icon = "✅" if result.tool_correct else "❌"
            params_icon = "✅" if result.params_correct else "❌"

            html_rows.append(f"""
            <tr style="background-color: {status_color};">
                <td>{result.test_case.category}</td>
                <td>{result.test_case.query[:60]}{'...' if len(result.test_case.query) > 60 else ''}</td>
                <td>{result.test_case.expected_tool}({result.test_case.expected_params})</td>
                <td>{result.actual_selection.tool_name}({result.actual_selection.parameters})</td>
                <td>{tool_icon}</td>
                <td>{params_icon}</td>
                <td>{result.execution_time_ms/1000:.1f}s</td>
            </tr>""")
        
        # Category breakdown
        category_rows = []
        for category, stats in summary.category_results.items():
            category_rows.append(f"""
            <tr>
                <td>{category}</td>
                <td>{stats['total']}</td>
                <td>{stats['correct']}</td>
                <td>{stats['accuracy']:.1%}</td>
            </tr>""")
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>MCP Tool Selection Evaluation Report</title>
            <style>
                body {{ font-family: -apple-system, BlinkMacSystemFont, sans-serif; margin: 40px; }}
                h1 {{ color: #2c3e50; }}
                table {{ border-collapse: collapse; width: 100%; margin: 20px 0; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f8f9fa; font-weight: bold; }}
                .summary {{ background: #f8f9fa; padding: 20px; margin: 20px 0; border-radius: 5px; }}
                .metric {{ display: inline-block; margin: 10px; padding: 15px; background: white; border-radius: 5px; border-left: 4px solid #007bff; }}
            </style>
        </head>
        <body>
            <h1>🔧 MCP Tool Selection Evaluation Report</h1>
            <p>Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}</p>
            
            <div class="summary">
                <h2>📊 Summary Metrics</h2>
                <div class="metric">
                    <strong>Overall Accuracy</strong><br>
                    {summary.overall_accuracy:.1%} ({sum(1 for r in self.results if r.overall_correct)}/{summary.total_tests})
                </div>
                <div class="metric">
                    <strong>Tool Selection</strong><br>
                    {summary.tool_selection_accuracy:.1%} accurate
                </div>
                <div class="metric">
                    <strong>Required Parameters</strong><br>
                    {summary.parameter_accuracy:.1%} accurate
                </div>
                <div class="metric">
                    <strong>Execution Time</strong><br>
                    {summary.execution_time_ms/1000:.1f}s total
                </div>
            </div>
            
            <h2>📈 Results by Category</h2>
            <table>
                <thead>
                    <tr>
                        <th>Category</th>
                        <th>Total Tests</th>
                        <th>Correct</th>
                        <th>Accuracy</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(category_rows)}
                </tbody>
            </table>
            
            <h2>📋 Detailed Results</h2>
            <table>
                <thead>
                    <tr>
                        <th>Category</th>
                        <th>Query</th>
                        <th>Expected Tool + Params</th>
                        <th>Actual Tool + Params</th>
                        <th>Tool</th>
                        <th>Required Params</th>
                        <th>Time</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(html_rows)}
                </tbody>
            </table>
        </body>
        </html>
        """
        
        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(html_content)
            logger.info(f"Report saved to: {output_path}")
        
        return html_content
    
    def print_summary(self):
        """Print a formatted summary to console."""
        if not self.results:
            print("No results to summarize.")
            return
        
        total_time_ms = sum(r.execution_time_ms for r in self.results)
        summary = self._generate_summary(total_time_ms / 1000)
        
        print("\n" + "="*60)
        print("🔧 MCP Tool Selection Evaluation Summary")
        print("="*60)
        
        print(f"\n📊 Overall Results:")
        print(f"  Total Tests: {summary.total_tests}")
        print(f"  Overall Accuracy: {summary.overall_accuracy:.1%}")
        print(f"  Tool Selection Accuracy: {summary.tool_selection_accuracy:.1%}")
        print(f"  Required Parameters Accuracy: {summary.parameter_accuracy:.1%}")
        
        print(f"\n📈 Results by Category:")
        for category, stats in summary.category_results.items():
            print(f"  {category}: {stats['accuracy']:.1%} ({stats['correct']}/{stats['total']})")
        
        print(f"\n⚡ Performance:")
        print(f"  Total Time: {summary.execution_time_ms/1000:.1f}s")
        print(f"  Average per Test: {summary.execution_time_ms/summary.total_tests/1000:.1f}s")
        
        # Show some examples of incorrect selections
        incorrect_results = [r for r in self.results if not r.overall_correct and not r.error]
        if incorrect_results:
            print(f"\n❌ Sample Incorrect Selections:")
            for result in incorrect_results[:3]:  # Show up to 3 examples
                print(f"  Query: '{result.test_case.query}'")
                print(f"  Expected: {result.test_case.expected_tool}")
                print(f"  Got: {result.actual_selection.tool_name}")
                print(f"  Reasoning: {result.actual_selection.reasoning}")
                print()