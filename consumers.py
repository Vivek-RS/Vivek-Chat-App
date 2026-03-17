import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from core.models import User, Message

class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope['user']
        if self.user.is_authenticated:
            self.other_user_id = self.scope['url_route']['kwargs']['user_id']
            ids = sorted([int(self.user.id), int(self.other_user_id)])
            self.room_group_name = f'chat_{ids[0]}_{ids[1]}'
            await self.channel_layer.group_add(self.room_group_name, self.channel_name)
            await self.accept()
        else:
            await self.close()

    async def receive(self, text_data):
        data = json.loads(text_data)
        message = data.get('message', '').strip()
        if message:
            await self.save_message(message)
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'chat_message',
                    'message': message,
                    'sender_id': self.user.id
                }
            )

    async def chat_message(self, event):
        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def save_message(self, content):
        receiver = User.objects.get(id=self.other_user_id)
        return Message.objects.create(sender=self.user, receiver=receiver, content=content)