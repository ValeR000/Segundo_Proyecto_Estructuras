from screens import menu_screen, start_screen

state = "start"

while state != "quit":
    match state:
        case "start":
            state = start_screen.renderStartScreen()
        case "menu":
            state = menu_screen.renderMenuScreen()

        

exit()