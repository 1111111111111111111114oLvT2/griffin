#!/bin/bash

# stop_griffin.sh - Script to stop all Griffin project services
# Usage: ./stop_griffin.sh

set -e
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if we have the necessary tools for terminal management
HAS_WMCTRL=$(command -v wmctrl > /dev/null 2>&1 && echo "yes" || echo "no")
HAS_XDOTOOL=$(command -v xdotool > /dev/null 2>&1 && echo "yes" || echo "no")

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

section() {
    echo -e "\n${GREEN}=== $1 ===${NC}\n"
}

stop_by_port() {
    local port=$1
    local service_name=$2

    local pid=$(lsof -ti:$port 2>/dev/null)
    if [ -n "$pid" ]; then
        echo -e "${BLUE}Stopping $service_name (PID: $pid) on port $port...${NC}"
        kill -15 $pid 2>/dev/null || true
        sleep 1

        # Check if it's still running and force kill if necessary
        if ps -p $pid >/dev/null 2>&1; then
            echo -e "${YELLOW}$service_name still running. Force killing...${NC}"
            kill -9 $pid 2>/dev/null || true
        fi

        echo -e "${GREEN}$service_name stopped.${NC}"
    else
        echo -e "${YELLOW}No process found running on port $port ($service_name).${NC}"
    fi
}

stop_by_pattern() {
    local pattern=$1
    local service_name=$2

    local pids=$(pgrep -f "$pattern" 2>/dev/null)
    if [ -n "$pids" ]; then
        echo -e "${BLUE}Stopping $service_name processes matching '$pattern'...${NC}"
        echo -e "${BLUE}Found PIDs: $pids${NC}"

        for pid in $pids; do
            kill -15 $pid 2>/dev/null || true
        done

        sleep 1

        # Check if any are still running and force kill if necessary
        local remaining_pids=$(pgrep -f "$pattern" 2>/dev/null)
        if [ -n "$remaining_pids" ]; then
            echo -e "${YELLOW}Some $service_name processes still running. Force killing...${NC}"
            for pid in $remaining_pids; do
                kill -9 $pid 2>/dev/null || true
            done
        fi

        echo -e "${GREEN}$service_name processes stopped.${NC}"
    else
        echo -e "${YELLOW}No processes found matching pattern '$pattern' ($service_name).${NC}"
    fi
}

main() {
    section "Stopping Griffin Services"

    # stop_by_port 8000 "Django Application"

    # stop_by_pattern "python3 manage.py runserver" "Django Application"

    stop_by_port 8081 "Harpie Service"

    stop_by_pattern "griffin-gateway" "Griffin Gateway"

    stop_by_pattern "python3 -m daemon" "Main Daemon"

    stop_by_pattern "run_griffin.sh" "Griffin Script Terminals"

    # Make sure to catch any Python processes related to our virtual environment
    stop_by_pattern "myenv/bin/python" "Python Virtual Environment Processes"

    section "Closing Terminal Windows"

    SERVICE_TITLES=(
        "Griffin Gateway" "gateway" "griffin-gateway"
        "Harpie Service" "harpie" "npm start"
        # "Django App" "manage.py" "runserver"
        "Griffin Daemon" "daemon" "python3 -m daemon"
    )

    if [ "$HAS_WMCTRL" = "yes" ]; then
        echo -e "${BLUE}Closing terminal windows using wmctrl...${NC}"

        window_list=$(wmctrl -l)

        for title in "${SERVICE_TITLES[@]}"; do
            wmctrl -c "$title" 2>/dev/null || true

            echo "$window_list" | grep -i "$title" | awk '{print $1}' | while read -r wid; do
                wmctrl -i -c "$wid" 2>/dev/null || true
            done
        done

        for terminal in "Terminal" "terminal" "gnome-terminal" "xterm"; do
            wmctrl -c "$terminal" 2>/dev/null || true
        done

        echo -e "${GREEN}Terminal windows closed.${NC}"
    elif [ "$HAS_XDOTOOL" = "yes" ]; then
        echo -e "${BLUE}Closing terminal windows using xdotool...${NC}"

        for title in "${SERVICE_TITLES[@]}"; do
            window_ids=$(xdotool search --name "$title" 2>/dev/null) || true

            for window_id in $window_ids; do
                xdotool windowactivate "$window_id" 2>/dev/null || true
                xdotool key --window "$window_id" alt+F4 2>/dev/null || true
                xdotool windowclose "$window_id" 2>/dev/null || true
                xdotool windowkill "$window_id" 2>/dev/null || true
            done
        done

        echo -e "${GREEN}Terminal windows closed.${NC}"
    else
        echo -e "${YELLOW}Terminal window management tools (wmctrl/xdotool) not found.${NC}"
        echo -e "${YELLOW}To automatically close terminal windows, install one of these tools:${NC}"
        echo -e "${YELLOW}  sudo apt install wmctrl${NC}"
        echo -e "${YELLOW}  or${NC}"
        echo -e "${YELLOW}  sudo apt install xdotool${NC}"
    fi

    echo -e "${BLUE}Attempting to close any remaining terminal processes...${NC}"
    for term in "gnome-terminal" "xterm" "konsole" "terminator"; do
        pkill -f "$term" 2>/dev/null || true
    done

    section "Cleanup Complete"
    echo -e "${GREEN}All Griffin services have been stopped.${NC}"

    if [ "$HAS_WMCTRL" = "no" ] && [ "$HAS_XDOTOOL" = "no" ]; then
        echo -e "${YELLOW}You may need to manually close any remaining terminal windows.${NC}"
    fi
}

main
