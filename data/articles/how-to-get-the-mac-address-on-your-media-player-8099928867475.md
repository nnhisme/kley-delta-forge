# How to get the MAC Address on your media player

Article URL: https://support.optisigns.com/hc/fr/articles/8099928867475-How-to-get-the-MAC-Address-on-your-media-player

Si votre équipe informatique recherche l'adresse MAC de votre lecteur multimédia, vous pouvez suivre cet article pour obtenir l'adresse MAC de vos appareils.

Dans cet article, nous vous guiderons sur la façon d'obtenir l'adresse MAC sur ces appareils.

- OptiSigns Android Stick
- Fire Stick
- Raspberry Pi
- Windows

### 1) Comment obtenir l'adresse MAC sur l'OptiSigns Android Stick

1. Allez sur la page d'accueil Android > Paramètres

![mceclip0.png](https://support.optisigns.com/hc/article_attachments/43405594815891)

2. Cliquez sur "Réseau et Internet"

![mceclip1.png](https://support.optisigns.com/hc/article_attachments/43405574887827)

3. Sélectionnez "le nom SSID de votre wifi"

![mceclip2.png](https://support.optisigns.com/hc/article_attachments/43405574888467)

4. Vous verrez l'adresse MAC de votre appareil.

![mceclip3.png](https://support.optisigns.com/hc/article_attachments/43405594818707)

### 2) Comment obtenir l'adresse MAC sur le Fire Stick

1. Allez sur la page d'accueil Fire Stick > Paramètres > Mon Fire TV

![mceclip6.png](https://support.optisigns.com/hc/article_attachments/43405574897299)

2. Cliquez sur "À propos"

![mceclip7.png](https://support.optisigns.com/hc/article_attachments/43405594821011)

3. Puis allez dans "Réseau", vous verrez l'adresse MAC

![mceclip8.png](https://support.optisigns.com/hc/article_attachments/43405574902035)

### 3) Comment obtenir l'adresse MAC sur le Raspberry Pi

1. Ouvrez le "**terminal**"

![mceclip12.png](https://support.optisigns.com/hc/article_attachments/43405594831123)

2. Tapez la commande

```
ifconfig
```

3. Le résultat sera comme ceci, vérifiez la section eth0 si vous utilisez une connexion filaire. Vérifiez la section wlan0 si vous utilisez une connexion WiFi.

![mceclip11.png](https://support.optisigns.com/hc/article_attachments/43405574905491)

L'adresse MAC est visible après le mot-clé **"ether"**.

### 4) Comment obtenir l'adresse MAC sur Windows

1. Entrez **cmd** dans la barre de recherche en bas à gauche de votre écran. Vous verrez l'"Invite de commandes" et cliquez dessus

![mceclip15.png](https://support.optisigns.com/hc/article_attachments/43405594833043)

Cela s'affichera comme ceci.

![mceclip14.png](https://support.optisigns.com/hc/article_attachments/43405594834963)

2. Tapez la commande

```
ipconfig /all
```

![mceclip17.png](https://support.optisigns.com/hc/article_attachments/43405594835859)

3. Naviguez jusqu'à la section "Carte réseau sans fil Wi-Fi" ou "Carte Ethernet" selon que vous vous connectez via un réseau sans fil ou filaire. L'adresse MAC sera affichée à côté de "Adresse physique".

![mceclip16.png](https://support.optisigns.com/hc/article_attachments/43405574912787)

## C'est tout !

Si vous avez des questions supplémentaires, des préoccupations ou des commentaires concernant OptiSigns, n'hésitez pas à contacter notre équipe d'assistance à [support@optisigns.com](mailto:support@optisigns.com)
