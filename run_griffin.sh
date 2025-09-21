#!/bin/bash

# run_griffin.sh - Script to start all Griffin project services
# Usage: ./run_griffin.sh

set -e
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

section() {
    echo -e "\n${GREEN}=== $1 ===${NC}\n"
}

handle_error() {
    echo -e "${RED}ERROR: $1${NC}"
    exit 1
}

run_in_terminal() {
    local title="$1"
    local command="$2"
    local log_file="$3"

    mkdir -p "$SCRIPT_DIR/logs"

    if command -v gnome-terminal &> /dev/null; then
        gnome-terminal --title="GRIFFIN: $title" -- bash -c "echo -e '\033]0;GRIFFIN: $title\007'; $command 2>&1 | tee '$SCRIPT_DIR/logs/$log_file'; exec bash"
    elif command -v xterm &> /dev/null; then
        xterm -T "GRIFFIN: $title" -e "bash -c 'echo -e \"\033]0;GRIFFIN: $title\007\"; $command 2>&1 | tee \"$SCRIPT_DIR/logs/$log_file\"; exec bash'" &
    else
        echo -e "${YELLOW}Warning: Neither gnome-terminal nor xterm found. Running in background.${NC}"
        bash -c "$command > '$SCRIPT_DIR/logs/$log_file' 2>&1" &
    fi

    sleep 3
}

check_requirements() {
    section "Checking Requirements"

    command -v python3 &> /dev/null || handle_error "Python 3 is required but not installed"
    command -v cargo &> /dev/null || handle_error "Rust/Cargo is required but not installed"
    command -v npm &> /dev/null || handle_error "Node.js/npm is required but not installed"

    echo -e "${BLUE}All required tools are available.${NC}"
}

start_gateway() {
    section "Starting Griffin Gateway"

    cd "$SCRIPT_DIR"
    run_in_terminal "Griffin_Gateway" "cd '$SCRIPT_DIR' && RUST_LOG=info ./crates/griffin_gateway/release/griffin-gateway" "gateway.log"

    echo -e "${CYAN}Griffin Gateway starting...${NC}"
}

start_harpie() {
    section "Starting Harpie Service"

    cd "$SCRIPT_DIR/services/harpie"
    run_in_terminal "Harpie_Service" "cd '$SCRIPT_DIR/services/harpie' && npm start" "harpie.log"

    echo -e "${CYAN}Harpie Service starting on http://127.0.0.1:8081/${NC}"
}

# start_django() {
#     section "Starting Django Application"

#     cd "$SCRIPT_DIR/app"
#     source myenv/bin/activate

#     if ! pip list | grep -q "gunicorn"; then
#         echo -e "${YELLOW}Gunicorn not found. Installing...${NC}"
#         pip install gunicorn
#     fi

#     echo -e "${BLUE}Running database migrations...${NC}"
#     python3 manage.py migrate

#     echo -e "${BLUE}Collecting static files...${NC}"
#     python3 manage.py collectstatic --noinput

#     run_in_terminal "Django_App" "cd '$SCRIPT_DIR/app' && source myenv/bin/activate && gunicorn griffin.wsgi --bind 127.0.0.1:8000" "django.log"

#     echo -e "${CYAN}Django Application starting with Gunicorn on http://127.0.0.1:8000...${NC}"
# }

start_daemon() {
    section "Starting Main Daemon"

    cd "$SCRIPT_DIR/app"

    if [ -d "myenv" ]; then
        echo -e "${BLUE}Activating Python virtual environment...${NC}"
        run_in_terminal "Griffin Daemon" "cd '$SCRIPT_DIR/app' && source myenv/bin/activate && python3 -m daemon -i 300" "daemon.log"
    else
        echo -e "${YELLOW}Warning: Virtual environment 'myenv' not found. Creating a new one...${NC}"
        python3 -m venv myenv
        source myenv/bin/activate
        pip install -r requirements.txt
        run_in_terminal "Griffin_Daemon" "cd '$SCRIPT_DIR/app' && source myenv/bin/activate && python3 -m daemon -i 300" "daemon.log"
    fi

    echo -e "${CYAN}Main Daemon starting with 300s interval...${NC}"
}

main() {
    section "Griffin Project Startup"

    check_requirements
    start_gateway
    echo -e "${YELLOW}Waiting 10 seconds for Gateway to initialize...${NC}"
    sleep 10

    start_harpie
    echo -e "${YELLOW}Waiting 10 seconds for Harpie Service to initialize...${NC}"
    sleep 10

    # start_django
    # echo -e "${YELLOW}Waiting 10 seconds for Django to initialize...${NC}"
    # sleep 10

    start_daemon

    section "All Services Started"
    echo -e "${GREEN}All Griffin services have been started successfully!${NC}"
    echo -e "${BLUE}Service logs are available in the logs directory.${NC}"
    echo -e "${YELLOW}To stop individual services: Press Ctrl+C in their terminal windows.${NC}"
    echo -e "${YELLOW}To stop all services: Run ./stop_griffin.sh${NC}"
}

main
