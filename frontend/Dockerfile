FROM nginx:alpine

RUN sed -i 's/listen\( \)*80;/listen 8501;/' /etc/nginx/conf.d/default.conf

COPY chat.html /usr/share/nginx/html/index.html

EXPOSE 8501

