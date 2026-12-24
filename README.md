# python-based minimal server display

### This project uses the socket library to communicate between two computers (or processes on a computer) to display a minimal dashboard on the client computer
### BE WARNED - this project has numerous issues/bugs that I will likely not be fixing, and is also very scuffed

#### Additionally, the `server.py` file is not the file that listens on a port. It instead attempts to connect to the client. server.py is called server.py because it is meant to be running on the server, and I don't know why I did this

### Structure
`server/server.py` - handles gathering the data (running docker containers, cpu data, memory data, disk data, network card data, active connection data, and server tick time to gather all of this data)
In `TEST_MODE`, attempts to connect to `localhost:65469`, otherwise `192.168.0.169:65469`

`client/client.py` - listens on a port for the server to connect, receives data, processes it, and displays it using the Textual library
In `TEST_MODE`, listens on `localhost:65469`, otherwise `192.168.0.169:65469`

`client/client_debugtesting.py` was a testing file that is now out of date

`client/etext2` was going to be used to send texts with errors, but never quite worked how I wanted it to. etext2 is a library made by me

`testing.py` is where I was testing various things

`docker-testing` was me testing the `docker-py` library

`ui.py` was a UI test. Same with `ui testing.py`

### Debugging
`client/client.py` utilizes a second socket connection to `localhost:65470` to print debug messages, as the Textual display covers the whole console window. This happens when `DEBUG_MODE` is true, and if `DEBUG_MODE` is `True` and it cannot connect to the debugger, the code will not start.

`debug_recv.py` is the listener. It binds to `localhost:65470` and waits for a password to be sent, and then listens for debug messages
