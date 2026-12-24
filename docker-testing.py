import docker

client = docker.from_env()

for container in client.containers.list():
    print(container.name, container.image, container.status, container.health)
