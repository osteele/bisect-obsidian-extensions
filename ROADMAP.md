# Roadmap

## Planned Features

### 1. Multi-Extension Conflict Detection

**Problem**: Some issues are caused by interactions between two or more specific plugins, not by a single plugin alone. The current binary search finds one problematic plugin but doesn't identify which other plugin(s) it conflicts with.

**Proposed Solution**: Add a `--find-conflicts` mode that identifies plugin interaction issues.

#### How It Would Work:

##### Phase 1: Identify Primary Suspect
1. Run standard binary search to find the first problematic plugin
2. If problem persists when that plugin is disabled alone, flag it as having interaction issues

##### Phase 2: Find Interaction Partners
1. Keep the primary suspect enabled
2. Binary search through the remaining plugins to find which one(s) interact badly with it
3. Test with ONLY the suspect pair/group enabled to confirm the interaction

##### Phase 3: Exhaustive Pair Testing (Optional)
For thorough testing when binary search is inconclusive:
1. Test the primary suspect with each other plugin individually
2. Build a conflict matrix showing which pairs cause issues
3. Optionally test triplets if pair testing doesn't reproduce the issue

#### Command Line Interface:
```bash
# Find all plugins that conflict with a specific plugin
./bisect-obsidian-extensions.py ~/vault --find-conflicts dataview

# Automatically detect and map all conflicts
./bisect-obsidian-extensions.py ~/vault --find-conflicts --exhaustive

# Test specific combinations
./bisect-obsidian-extensions.py ~/vault --test-combo "plugin1,plugin2,plugin3"
```

#### Output Format:
```
CONFLICT ANALYSIS COMPLETE
========================

Confirmed Conflicts:
  ✗ dataview + templater (causes freeze on startup)
  ✗ dataview + buttons + templater (causes memory leak)

Tested Combinations: 47
Conflicts Found: 2

Recommended Action:
  Disable either 'dataview' or 'templater' to avoid conflicts
```

#### Implementation Considerations:
- Cache test results to avoid retesting combinations
- Implement timeout detection for hanging plugin combinations
- Add progress bar for exhaustive testing mode
- Consider parallel testing of independent combinations
- Save conflict reports for sharing with plugin developers

### 2. Performance Impact Analysis

**Problem**: Some plugins don't cause crashes but significantly impact performance.

**Proposed Solution**: Measure startup time and memory usage with different plugin configurations.

#### Features:
- Benchmark mode that tests each plugin's performance impact
- Generate performance report ranking plugins by resource usage
- Identify plugins that slow down startup time
- Memory usage tracking

### 3. Configuration Export/Import

**Problem**: Users may want to share their problematic configurations or test on different machines.

**Proposed Solution**: Export/import test sessions and results.

#### Features:
- Export test history as JSON
- Import previous test sessions to continue bisecting
- Share problematic configurations for debugging
- Generate test reports for plugin developers

### 4. Automated Issue Detection

**Problem**: Users must manually determine if each configuration is "good" or "bad".

**Proposed Solution**: Automated detection of common issues.

#### Detectable Issues:
- Startup crashes (process exits unexpectedly)
- Hanging (no response within timeout)
- High CPU usage (>90% for extended period)
- Console errors (monitor Obsidian's console output)
- Memory leaks (steady memory increase over time)

### 5. Plugin Dependency Resolution

**Problem**: Some plugins depend on others and shouldn't be tested in isolation.

**Proposed Solution**: Respect plugin dependencies during testing.

#### Features:
- Parse plugin manifests for dependencies
- Keep required dependencies enabled during tests
- Warn when testing might be invalid due to missing dependencies
- Build dependency graph visualization

### 6. Smart Test Ordering

**Problem**: Random bisection might take more steps than necessary.

**Proposed Solution**: Use heuristics to test more likely culprits first.

#### Heuristics:
- Test recently updated plugins first
- Prioritize plugins with known compatibility issues
- Consider plugin complexity/size
- Use community-reported issue database
- Learn from previous test runs

### 7. Continuous Monitoring Mode

**Problem**: Issues may be intermittent or appear after extended use.

**Proposed Solution**: Monitor Obsidian over time with different configurations.

#### Features:
- Run Obsidian with test configuration for specified duration
- Monitor for crashes, hangs, or performance degradation
- Rotate through configurations automatically
- Generate long-term stability report

## Technical Debt & Improvements

### Code Quality
- Add comprehensive unit tests
- Implement proper logging system
- Add type hints throughout
- Create plugin system for extensions

### User Experience
- Add interactive TUI (Terminal User Interface) mode
- Implement undo/redo for test decisions
- Add pause/resume capability for long sessions
- Improve error messages and recovery

### Platform Support
- Add Windows support (currently macOS only)
- Add Linux support
- Support for Obsidian Installer vs. portable versions
- Handle different Obsidian data directory locations

### Integration
- GitHub integration for issue reporting
- Direct integration with Obsidian plugin registry
- Community database of known conflicts
- Automated updates for conflict database

## Future Architecture Considerations

### Obsidian Plugin Version

**Concept**: Transform this tool into a native Obsidian plugin for easier access and better integration.

#### Advantages:
- **User-friendly**: No need for Python or command-line knowledge
- **Native UI**: Use Obsidian's interface for configuration and feedback
- **Easy installation**: Install directly from Community Plugins
- **Better integration**: Access to Obsidian's API for monitoring
- **Cross-platform**: Automatically works on all platforms Obsidian supports

#### Technical Challenges:
- **State persistence**: Must save bisect state to filesystem to survive restarts
  - Save current test configuration
  - Track test history and results
  - Remember which plugins are confirmed good/bad
  - Store user responses and decisions
- **Self-disabling**: Plugin must be able to test configurations where it's disabled
- **Recovery mechanism**: Need fallback method if the plugin itself causes issues
- **Reload handling**: Must gracefully handle plugin reloads during testing

#### Implementation Approach:
1. **State Management**:
   - Create `.obsidian/bisect-state.json` to persist search state
   - Include current step, remaining plugins, test history
   - Add recovery mode that can resume from any point

2. **UI Components**:
   - Status bar item showing bisect progress
   - Modal for user feedback (good/bad/retry)
   - Settings tab for configuration options
   - Command palette integration for quick access

3. **Safety Features**:
   - Emergency reset via hotkey (works even if UI is frozen)
   - Safe mode detection to prevent infinite loops
   - Backup state before each test
   - Command-line fallback script for recovery

4. **Advanced Features**:
   - Real-time console monitoring
   - Performance metrics collection
   - Automatic issue detection (crashes, freezes)
   - Integration with Obsidian's debug mode

#### Migration Path:
1. Keep Python version as reference implementation
2. Develop plugin version with feature parity
3. Provide import/export for test sessions between versions
4. Maintain both versions for different use cases

## Contributing

We welcome contributions! Priority areas:
1. Windows/Linux platform support
2. Automated issue detection
3. Performance profiling
4. Test coverage

See CONTRIBUTING.md for guidelines (to be created).