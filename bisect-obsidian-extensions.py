#!/usr/bin/env python3

import argparse
import atexit
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import List, Set, Dict, Any, Optional


def find_config_file(vault_path: Path) -> Path:
    """Find the Obsidian configuration file for plugins."""
    config_path = vault_path / ".obsidian" / "community-plugins.json"
    if not config_path.exists():
        print(f"Error: Could not find config file at {config_path}")
        sys.exit(1)
    return config_path


def backup_config(config_path: Path) -> Path:
    """Create a backup of the configuration file."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = config_path.parent / f"community-plugins.backup.{timestamp}.json"
    shutil.copy2(config_path, backup_path)
    print(f"✓ Configuration backed up to: {backup_path}")
    return backup_path


def read_config(config_path: Path) -> List[str]:
    """Read the list of enabled plugins."""
    with open(config_path, 'r') as f:
        return json.load(f)


def write_config(config_path: Path, plugins: List[str]) -> None:
    """Write the list of enabled plugins."""
    with open(config_path, 'w') as f:
        json.dump(plugins, f, indent=2)


def restore_config(config_path: Path, backup_path: Path) -> None:
    """Restore the original configuration from backup."""
    shutil.copy2(backup_path, config_path)
    print(f"✓ Configuration restored from backup")


def kill_obsidian() -> None:
    """Kill any running Obsidian instances."""
    # Check if Obsidian is running
    result = subprocess.run(
        ["pgrep", "-x", "Obsidian"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        print("Closing existing Obsidian instance...")
        # Use SIGTERM first, then SIGKILL if needed
        subprocess.run(["pkill", "-x", "Obsidian"], check=False)
        time.sleep(2)  # Give it time to close gracefully
        
        # Check if still running and force kill if needed
        result = subprocess.run(["pgrep", "-x", "Obsidian"], capture_output=True)
        if result.returncode == 0:
            print("Force closing Obsidian...")
            subprocess.run(["pkill", "-9", "-x", "Obsidian"], check=False)
            time.sleep(1)


def launch_obsidian(vault_path: Path) -> None:
    """Launch Obsidian with the specified vault."""
    # Kill any running instance first
    kill_obsidian()
    
    # Extra delay after force quit to ensure OS has cleaned up
    time.sleep(1)
    
    # Try to launch Obsidian using URI scheme
    vault_name = vault_path.name
    uri = f"obsidian://open?vault={vault_name}"
    
    print(f"Launching Obsidian with vault: {vault_name}")
    subprocess.run(["open", uri], check=False)
    
    # Give Obsidian time to start
    time.sleep(3)


def get_user_response() -> str:
    """Get user response about the current test."""
    while True:
        print("\n" + "="*50)
        print("Test the current configuration and report:")
        print("  [g] Good - problem NOT present")
        print("  [b] Bad - problem IS present")
        print("  [r] Retry with same configuration")
        print("  [q] Quit and restore original settings")
        print("="*50)
        
        response = input("Your response: ").strip().lower()
        if response in ['g', 'b', 'r', 'q']:
            return response
        print("Invalid response. Please enter g, b, r, or q.")


def calculate_steps_remaining(n: int) -> int:
    """Calculate the maximum number of steps remaining in binary search."""
    if n <= 1:
        return 0
    return math.ceil(math.log2(n))


def print_bisect_status(confirmed_good: Set[str], remaining_plugins: Set[str], steps_left: int) -> None:
    """Print the current bisect status header."""
    print(f"\n" + "="*60)
    print(f"Status: {len(confirmed_good)} confirmed good, {len(remaining_plugins)} potentially problematic")
    
    if steps_left > 0:
        print(f"Bisecting: {steps_left} step{'s' if steps_left != 1 else ''} left to test after this")
    else:
        print(f"Bisecting: this should be the final test")
    print("="*60)


def print_test_group(plugins: Set[str], total_enabled: int) -> None:
    """Print information about the group being tested."""
    print(f"--- Testing with {total_enabled} plugins enabled ---")
    print(f"Testing this group of {len(plugins)} plugins:")
    for plugin in sorted(plugins):
        print(f"  • {plugin}")


def test_plugin_configuration(vault_path: Path, config_path: Path, plugins: List[str]) -> str:
    """Test a specific plugin configuration and get user response."""
    write_config(config_path, plugins)
    launch_obsidian(vault_path)
    
    while True:
        response = get_user_response()
        if response in ['q', 'g', 'b']:
            return response
        elif response == 'r':
            print("Retrying with same configuration...")
            launch_obsidian(vault_path)


def analyze_plugin_interaction(problematic_plugin: str, confirmed_good: Set[str]) -> None:
    """Analyze when a single plugin was isolated but problem persists without it."""
    print("\n" + "="*60)
    print("PLUGIN INTERACTION DETECTED")
    print("="*60)
    
    print(f"\nThe bisect successfully isolated: '{problematic_plugin}'")
    print(f"However, the problem persists when this plugin is disabled.")
    print(f"\nThis indicates '{problematic_plugin}' is involved in a problematic interaction")
    print(f"with one or more of the {len(confirmed_good)} other plugins.")


def print_interaction_next_steps(problematic_plugin: str) -> None:
    """Print recommended next steps when plugin interaction is detected."""
    print("\n" + "="*60)
    print("RECOMMENDED NEXT STEPS:")
    print("="*60)
    print(f"1. Keep '{problematic_plugin}' disabled and run bisect again to find its interaction partner")
    print(f"2. OR re-enable '{problematic_plugin}' and disable other recently updated plugins")
    print(f"3. Check the console logs when the problem occurs for error messages")
    print(f"4. Report the interaction issue to the '{problematic_plugin}' plugin developer")


def binary_search(vault_path: Path, config_path: Path, all_plugins: List[str], excluded_plugin: Optional[str] = None) -> str | None:
    """Perform binary search to find the problematic plugin.
    
    Strategy: 
    - Assumes user has already confirmed problem exists with ALL plugins
    - Start with half enabled
    - If problem occurs: problematic plugin is in the enabled half, continue bisecting those
    - If no problem: problematic plugin is in the disabled half, switch to bisecting those
    """
    
    print(f"\nStarting binary search with {len(all_plugins)} enabled plugins")
    if excluded_plugin:
        print(f"Note: '{excluded_plugin}' has been temporarily excluded from testing")
    print("(Assuming you've already confirmed the problem exists with all plugins enabled)\n")
    
    # Start with all plugins as potentially problematic
    suspect_plugins = set(all_plugins)  # Plugins that might contain the problem
    confirmed_good = set()  # Plugins confirmed to not cause the problem  
    test_history = []  # Track all test results for analysis
    
    while len(suspect_plugins) > 1:
        steps_left = calculate_steps_remaining(len(suspect_plugins)) - 1
        
        # Show current status
        print(f"\n" + "="*60)
        print(f"Status: {len(confirmed_good)} confirmed good, {len(suspect_plugins)} potentially problematic")
        
        if steps_left > 0:
            print(f"Bisecting: {steps_left} step{'s' if steps_left != 1 else ''} left to test after this")
        else:
            print(f"Bisecting: this should be the final test")
        print("="*60)
        
        # Split suspect plugins in half
        plugins_list = sorted(list(suspect_plugins))
        mid = len(plugins_list) // 2
        test_half = set(plugins_list[:mid])
        other_half = set(plugins_list[mid:])
        
        # Test with only this half of the suspects enabled (plus all confirmed good)
        # This ensures we're testing if the problem is in this specific half
        test_config = sorted(list(test_half | confirmed_good))
        
        print(f"--- Testing with {len(test_config)} plugins enabled ---")
        print(f"Testing this group of {len(test_half)} suspect plugins:")
        for plugin in sorted(test_half):
            print(f"  • {plugin}")
        if confirmed_good:
            print(f"Plus {len(confirmed_good)} confirmed good plugins (not shown)")
        
        response = test_plugin_configuration(vault_path, config_path, test_config)
        
        if response == 'q':
            return None
        elif response == 'b':
            # Problem present - the problematic plugin is in test_half
            print(f"✗ Problem found. Bad plugin is in this group of {len(test_half)} plugins.")
            test_history.append({'plugins': test_half, 'result': 'bad', 'config': set(test_config)})
            # The other half is confirmed good
            confirmed_good.update(other_half)
            suspect_plugins = test_half
        elif response == 'g':
            # Problem not present - the problematic plugin is in other_half
            print(f"✓ This group is good. Problem must be in the other {len(other_half)} plugins.")
            test_history.append({'plugins': test_half, 'result': 'good', 'config': set(test_config)})
            # This half is confirmed good
            confirmed_good.update(test_half)
            suspect_plugins = other_half
    
    if len(suspect_plugins) == 1:
        problematic_plugin = list(suspect_plugins)[0]
        
        # Confirm by testing with just this plugin disabled
        print(f"\n" + "="*60)
        print(f"Final status: {len(confirmed_good)} confirmed good, 1 suspect")
        print(f"Bisecting: confirming the problematic plugin")
        print("="*60)
        print(f"--- Confirming by testing WITHOUT plugin: {problematic_plugin} ---")
        print(f"(All {len(all_plugins)-1} other plugins will be enabled)")
        
        test_config = sorted([p for p in all_plugins if p != problematic_plugin])
        response = test_plugin_configuration(vault_path, config_path, test_config)
        
        if response == 'q':
            return None
        elif response == 'g':
            print(f"\n✓ Confirmed: The problematic plugin is '{problematic_plugin}'")
            return problematic_plugin
        elif response == 'b':
            print(f"\n⚠ Problem still present without '{problematic_plugin}'")
            analyze_plugin_interaction(problematic_plugin, confirmed_good)
            print_interaction_next_steps(problematic_plugin)
            kill_obsidian()  # Clean up after final test
            
            # Ask if user wants to keep it disabled to find interaction partner
            print(f"\nSince '{problematic_plugin}' is involved in the problem:")
            keep_disabled = input("Keep it disabled and search for other problematic plugins? [Y/n]: ").strip().lower()
            if keep_disabled != 'n':
                final_config = [p for p in all_plugins if p != problematic_plugin]
                write_config(config_path, final_config)
                print(f"✓ Configuration saved with '{problematic_plugin}' disabled")
                print(f"You can now run the bisect again to find other problematic plugins.")
            return problematic_plugin  # Return the plugin even though it's an interaction
    
    return None


class CleanupHandler:
    """Handles cleanup on exit, ensuring configuration is restored."""
    
    def __init__(self):
        self.config_path: Optional[Path] = None
        self.backup_path: Optional[Path] = None
        self.should_restore = True
        self.cleanup_done = False
        
    def setup(self, config_path: Path, backup_path: Path):
        """Set up the paths for cleanup."""
        self.config_path = config_path
        self.backup_path = backup_path
        
    def disable_restore(self):
        """Disable automatic restoration (when user chooses to keep changes)."""
        self.should_restore = False
        
    def cleanup(self, signum=None, frame=None):
        """Perform cleanup, restoring configuration if needed."""
        if self.cleanup_done:
            return  # Avoid double cleanup
            
        self.cleanup_done = True
        
        if self.should_restore and self.config_path and self.backup_path:
            if signum is not None:
                print(f"\n\nReceived signal {signum}. Cleaning up...")
            print("Restoring original configuration...")
            try:
                shutil.copy2(self.backup_path, self.config_path)
                print("✓ Configuration restored from backup")
            except Exception as e:
                print(f"Warning: Could not restore configuration: {e}")
        
        if signum is not None:
            sys.exit(128 + signum if signum > 0 else 1)


# Global cleanup handler
cleanup_handler = CleanupHandler()


def main():
    global cleanup_handler
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description="Binary search tool to identify problematic Obsidian plugins",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  %(prog)s ~/Obsidian/MyVault              # Auto-exclude lazy-plugins
  %(prog)s ~/Obsidian/MyVault --keep-lazy  # Include lazy-plugins in search"""
    )
    parser.add_argument(
        "vault_path",
        help="Path to your Obsidian vault"
    )
    parser.add_argument(
        "--keep-lazy",
        action="store_true",
        help="Include lazy-plugins in the search (by default it's excluded as it interferes with testing)"
    )
    
    args = parser.parse_args()
    vault_path = Path(args.vault_path).expanduser().resolve()
    
    if not vault_path.exists():
        print(f"Error: Vault path does not exist: {vault_path}")
        sys.exit(1)
    
    if not vault_path.is_dir():
        print(f"Error: Vault path is not a directory: {vault_path}")
        sys.exit(1)
    
    print(f"Obsidian Extension Binary Search Tool")
    print(f"Vault: {vault_path}")
    
    # Find and backup configuration
    config_path = find_config_file(vault_path)
    backup_path = backup_config(config_path)
    
    # Set up cleanup handlers
    cleanup_handler.setup(config_path, backup_path)
    atexit.register(cleanup_handler.cleanup)
    signal.signal(signal.SIGINT, cleanup_handler.cleanup)
    signal.signal(signal.SIGTERM, cleanup_handler.cleanup)
    
    try:
        # Read initial configuration
        original_plugins = read_config(config_path)
        
        if not original_plugins:
            print("No plugins are currently enabled.")
            cleanup_handler.disable_restore()  # No changes were made
            sys.exit(0)
        
        # Handle lazy-plugins exclusion
        excluded_plugin = None
        plugins_to_test = original_plugins.copy()
        
        if not args.keep_lazy and 'lazy-plugins' in original_plugins:
            excluded_plugin = 'lazy-plugins'
            plugins_to_test.remove('lazy-plugins')
            print(f"\n⚠ Note: 'lazy-plugins' has been temporarily disabled for testing")
            print(f"  (it delays plugin loading, making tests unreliable)")
            print(f"  Use --keep-lazy to include it in the search\n")
            # Write config without lazy-plugins for testing
            write_config(config_path, plugins_to_test)
        
        print(f"Found {len(original_plugins)} enabled plugins")
        if excluded_plugin:
            print(f"Testing {len(plugins_to_test)} plugins (excluding {excluded_plugin})")
        
        # Perform binary search
        problematic_plugin = binary_search(vault_path, config_path, plugins_to_test, excluded_plugin)
        
        if problematic_plugin:
            print(f"\n" + "="*50)
            print(f"RESULT: The problematic plugin is: {problematic_plugin}")
            print(f"="*50)
            
            kill_obsidian()  # Clean up after testing
            
            # Ask if user wants to keep it disabled
            keep_disabled = input("\nKeep this plugin disabled? [y/N]: ").strip().lower()
            if keep_disabled == 'y':
                final_config = [p for p in original_plugins if p != problematic_plugin]
                write_config(config_path, final_config)
                print(f"✓ Configuration saved with '{problematic_plugin}' disabled")
                cleanup_handler.disable_restore()  # User chose to keep changes
            else:
                restore_config(config_path, backup_path)
                cleanup_handler.disable_restore()  # Already restored
        else:
            if excluded_plugin:
                print(f"\n⚠ Note: This search was conducted without '{excluded_plugin}'")
                print(f"The issue might be caused by '{excluded_plugin}' interacting with another plugin.")
                print(f"To test with '{excluded_plugin}' included, run:")
                print(f"  {sys.argv[0]} {args.vault_path} --keep-lazy")
                print(f"Warning: Including '{excluded_plugin}' may make issues intermittently reproducible.")
            print("\nSearch cancelled by user.")
            kill_obsidian()  # Clean up after testing
            restore_config(config_path, backup_path)
            cleanup_handler.disable_restore()  # Already restored
    
    except Exception as e:
        print(f"\nError occurred: {e}")
        # Cleanup will happen automatically via atexit
        raise


if __name__ == "__main__":
    main()