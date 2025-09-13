# Examples

This directory contains example scripts to help you get started with the MCP Testing Framework.

## Files

### `basic_usage.py`
Demonstrates the basic workflow:
- Creating test cases
- Configuring server connection
- Running evaluations
- Generating reports

To use this example:

1. Update the `server_config` with your MCP server command
2. Set your `GEMINI_API_KEY` environment variable
3. Run the script:

```bash
python examples/basic_usage.py
```

## Next Steps

1. **Create your own test suite** - See `test_suites/netquery/` for a complete example
2. **Read the test case docs** - Check `docs/TEST_CASES.md` for best practices
3. **Use the main script** - Run `python scripts/run_tests.py --help` for full options

## Tips

- Start with 5-10 simple test cases to validate your setup
- Focus on tool selection accuracy before worrying about complex parameters
- Use categories to organize your tests by intent (discovery, data_queries, etc.)
- Check the HTML reports to understand where your tool selection is failing