# Comment diffuser la TV en direct sur vos écrans avec OptiSigns

Article URL: https://support.optisigns.com/hc/fr/articles/10159088954387-Comment-diffuser-la-TV-en-direct-sur-vos-%C3%A9crans-avec-OptiSigns

Avec OptiSigns, vous pouvez afficher la télévision en direct de vos services de télévision par câble (tels que Xfinity, DIRECTV) sur vos écrans. Il existe 2 façons de le faire avec OptiSigns.

- Si vous utilisez un lecteur Windows et avez seulement besoin de l'afficher sur un seul écran, vous pouvez suivre l'approche d'entrée vidéo HDMI et utiliser l'application Live TV pour y parvenir. Vous pouvez consulter [cet article](https://support.optisigns.com/hc/en-us/articles/1500002042241) pour plus de détails.
- Si vous souhaitez diffuser sur plus d'un écran et utiliser n'importe quel lecteur multimédia, vous pouvez suivre ce document et utiliser l'application de streaming vidéo pour y parvenir.

L'application de streaming vidéo est utilisée pour s'abonner aux flux en direct transférés via HTTP, tels que HLS, DASH. HTTP est largement utilisé pour le transfert de données sur Internet, il est bien pris en charge sur presque toutes les plateformes, telles que Windows, Linux, Android, etc. Pour diffuser la télévision en direct, vous devrez obtenir un encodeur vidéo HDMI pour convertir la télévision en direct en flux HLS, tel que cet [encodeur vidéo HDMI URayCoder](https://a.co/d/ezieSsp). Ensuite, l'application de streaming vidéo peut être utilisée pour afficher la télévision en direct sur vos écrans, et vous pouvez utiliser le même flux HLS sur plusieurs écrans tant qu'ils sont sur le même réseau.

Dans ce document, nous allons parcourir comment afficher la télévision en direct en utilisant l'application de streaming vidéo. Cela comprend 3 étapes de haut niveau.

1. Configurer l'encodeur vidéo HDMI.
2. Créer l'application de streaming vidéo
3. Afficher la télévision en direct sur votre écran

Si vous avez déjà un système IPTV en place qui prend en charge HLS, vous pouvez ignorer l'étape 1 et configurer directement l'application de streaming vidéo pour l'afficher sur vos écrans.

**1. Configurer l'encodeur vidéo HDMI**

L'encodeur vidéo HDMI dispose d'une console d'administration pour gérer la configuration et les paramètres. Selon l'encodeur que vous utilisez, vous devrez y accéder différemment. Veuillez suivre les instructions de l'encodeur vidéo HDMI pour accéder à la console d'administration. Pour l'encodeur vidéo HDMI UrayCoder, l'adresse IP par défaut pour accéder à la console d'administration est 192.168.1.168

Une fois dans la console d'administration, veuillez accéder à la page des paramètres pour configurer le flux vidéo à utiliser. Dans ce cas, nous devrons nous assurer que le flux HLS est activé, les autres flux peuvent être désactivés.

![Console d'administration de l'encodeur URayCoder, page Main stream, ligne HLS URL sur Enable.](https://support.optisigns.com/hc/article_attachments/43405596742931)

Cliquez sur Appliquer après la modification, puis vous pourrez voir l'URL à utiliser pour le flux HLS depuis la page d'état.

![Page Status de l'encodeur listant les URL de flux ; l'URL HLS http://192.168.1.168/0.m3u8 indiquée.](https://support.optisigns.com/hc/article_attachments/43405576722195)

**2. Créer l'application de streaming vidéo**

Allez dans Fichiers/Ressources -> Applications pour créer une application de streaming vidéo. Il suffit de mettre l'URL du flux HLS de l'encodeur vidéo HDMI dans l'application de streaming vidéo, puis elle sera disponible pour utilisation. Vous pouvez consulter [cet article](https://support.optisigns.com/hc/en-us/articles/8369526604435) pour plus d'informations sur l'application de streaming vidéo.

.

![Boîte de dialogue de l'app Video Stream d'OptiSigns, Name rempli et l'URL HLS dans le champ URL.](https://support.optisigns.com/hc/article_attachments/55498122212371)

**3. Afficher la télévision en direct sur vos écrans**

Maintenant que l'application de streaming vidéo est disponible pour utilisation, vous pouvez l'assigner à tous les écrans sur lesquels vous souhaitez afficher la télévision en direct. Veuillez vous assurer que les écrans doivent être sur le même réseau que l'encodeur vidéo HDMI, afin que le flux HLS soit accessible par vos écrans. Pour plus d'informations sur la façon d'assigner du contenu aux écrans, vous pouvez consulter [cet article](https://support.optisigns.com/hc/en-us/articles/360016375153).

Vous pouvez également l'intégrer dans l'application d'écran divisé, ce qui vous permettra d'afficher d'autres informations en même temps que la télévision en direct. Vous pouvez consulter [cet article](https://support.optisigns.com/hc/en-us/articles/360026559573) pour plus de détails sur la configuration de plusieurs zones d'écran.

![Un téléviseur diffuse la TV en direct en écran partagé, à côté d'un fil social et d'un bandeau boursier.](https://support.optisigns.com/hc/article_attachments/43405576723219)

### **C'est tout ! Félicitations !**

Si vous avez des questions supplémentaires, des préoccupations ou des commentaires sur OptiSigns, n'hésitez pas à contacter notre équipe de support à [support@optisigns.com](mailto:support@optisigns.com)
