import logging, imaplib, smtplib, email, time, ssl, re, os
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from etext2.Message import Message
# from datetime import datetime
from etext2.errors import *
from email import encoders
import json

TEST_MODE = True

if TEST_MODE:
  with open("etext2/providers.json") as file:
    PROVIDERS = json.load(file)
  with open("etext2/reverse_mimetypes.json") as file:
    reverse_mimetypes = json.load(file)
else:
  with open("/home/dunno4321/client/etext2/providers.json") as file:
    PROVIDERS = json.load(file)
  with open("/home/dunno4321/client/etext2/reverse_mimetypes.json") as file:
    reverse_mimetypes = json.load(file)

# pattern_uid = re.compile(r'\d+ \(UID (?P<uid>\d+)\)')
# text_numbers = [
#   'sms.myboostmobile.com', 'text.republicwireless.com', 'mms.att.net',
#   'msg.fi.google.com', 'vmpix.com', 'tmomail.net', 'mailmymobile.net',
#   'txt.att.net', 'cspire1.com', 'message.ting.com', 'pm.sprint.com',
#   'myboostmobile.com', 'mymetropcs.com', 'sms.cricketwireless.net',
#   'mms.uscc.net', 'vtext.com', 'mypixmessages.com', 'vmobl.com',
#   'mms.cricketwireless.net', 'messaging.sprintpcs.com', 'mmst5.tracfone.com',
#   'email.uscc.net', 'vzwpix.com'
# ]


class EmailHandler:

  def __init__(self, email_, password, loglevel=logging.NOTSET):
    # logging.basicConfig(format="%(name)s:%(levelname)s:%(message)s")
    # self.logger = logging.getLogger("EmailHandler")
    # self.logger.setLevel(loglevel)
    # clear the log file
    # with open("etext2/log.log", "w") as file:
    #   file.write("")
    # file_handler = logging.FileHandler("etext2/log.log")
    # self.logger.addHandler(file_handler)
    # format: %(asctime)s:%(levelname)s:%(message)s

    self.email_ = email_
    self.password = password

    email_sender = smtplib.SMTP("smtp.gmail.com")
    email_sender.starttls(context=ssl.create_default_context())
    email_sender.login(email_, password)
    self.email_sender = email_sender

    # self.logger.info("Logged in")

  def send_text(self,
                phone_number: str,
                content,
                subject="",
                carrier="verizon"):
    # self.logger.warning("send_text is deprecated and might be removed if I feel like it")
    # self.logger.info(f"Sending a text to {phone_number}")
    phone_number = re.findall("\\d+", phone_number)
    if type(phone_number) == list:
      phone_number = phone_number[0]
    try:
      receiver = phone_number + "@" + PROVIDERS[carrier]["sms"]
    except:
      raise ProviderNotFoundException(
        "Provider %s is not one of the valid providers" % carrier)
    message = f"""Subject: {subject}
{content}"""
    self.email_sender.sendmail(self.email_, [receiver], message)
    # self.logger.info("Successfully texted {phone_number}")

  def send_mms_message(self,
                       phone_number: str,
                       text: str,
                       filename: str,
                       subject: str = "",
                       carrier="verizon"):
    # self.logger.warn("send_mms_message is deprecated and might be removed if I feel like it")
    phone_number = re.findall("\\d+", phone_number)
    with open(filename, "rb") as file:
      data = file.read()
    msg = MIMEMultipart()
    if subject != "":
      msg["Subject"] = subject
    msg["From"] = self.email_
    try:
      receiver = [phone_number + "@" + PROVIDERS[carrier]["mms"]]
      if PROVIDERS[carrier]["mms_support"]:
        msg["To"] = phone_number + "@" + PROVIDERS[carrier]["mms"]
      else:
        raise ProviderWithoutMMSException(
          "Provider %s does not have mms support!" % carrier)
    except:
      raise ProviderNotFoundException(
        "Provider %s is not one of the valid providers" % carrier)

    msg.attach(MIMEText(text))
    msg.attach(MIMEImage(data, name=os.path.basename(filename)))

    self.email_sender.sendmail(self.email_, receiver, msg.as_string())

  def send_message(self,
                   phone_number: str,
                   body: str,
                   subject: str = "",
                   files=[],
                   carrier="verizon",
                   iter=0):
    # self.logger.info(f"Sending message to {phone_number}...")
    try:
      data = []
      for file in files:
        with open(file, "rb") as f:
          data.append([file.lower(), f.read()])

      msg = MIMEMultipart()

      if subject != "":
        msg["Subject"] = subject
      msg["From"] = self.email_
      try:
        receiver = [phone_number + "@" + PROVIDERS[carrier]["mms"]]
        if PROVIDERS[carrier]["mms_support"]:
          msg["To"] = receiver[0]
        else:
          raise ProviderWithoutMMSException(
            "Provider %s does not have mms support!" % carrier)
      except:
        raise ProviderNotFoundException(
          "Provider %s is not one of the valid providers" % carrier)

      msg.attach(MIMEText(body))

      for file, binary_data in data:
        to_attach = MIMEBase("application", "octet-stream")
        to_attach.set_payload(binary_data)
        encoders.encode_base64(to_attach)
        to_attach.add_header(
          "Content-Disposition",
          'attachment; filename="%s"' % os.path.basename(file))
        msg.attach(to_attach)

      self.email_sender.sendmail(self.email_, receiver, msg.as_string())
      # self.logger.info(f"Successfully sent a text to {phone_number}")
    except Exception as e:
      iter += 1
      if iter <= 2:
        # self.logger.warn(f"Failed to send message, retrying... (attempt {iter + 1})")
        # self.logger.warn("Might have been logged out from inactivity")
        imap = imaplib.IMAP4_SSL("imap.gmail.com")
        imap.login(self.email_, self.password)
        imap.select(mailbox='inbox', readonly=False)
        self.imap = imap
  
        email_sender = smtplib.SMTP("smtp.gmail.com")
        email_sender.starttls(context=ssl.create_default_context())
        email_sender.login(self.email_, self.password)
        self.email_sender = email_sender
        return self.send_message(phone_number,
                                 body,
                                 subject=subject,
                                 files=files,
                                 carrier=carrier,
                                 iter=iter + 1)
      else:
        # self.logger.error("Failed to send message. Reason: " + str(e))
        return False
