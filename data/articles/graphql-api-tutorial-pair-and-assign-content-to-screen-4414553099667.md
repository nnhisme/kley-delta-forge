# GraphQL API Tutorial: Pair and Assign Content to Screen

Article URL: https://support.optisigns.com/hc/fr/articles/4414553099667-GraphQL-API-Tutorial-Pair-and-Assign-Content-to-Screen

Dans ce tutoriel, nous allons vous expliquer comment appairer un nouvel écran et lui assigner du contenu pour qu'il soit prêt à être utilisé via l'API. En général, cela implique 2 étapes. Tout d'abord, vous devrez appairer l'écran à votre compte. Ensuite, vous devrez mettre à jour l'écran pour le renommer et assigner le contenu à diffuser sur l'écran.

#### **1. Appairer l'écran**

Pour appairer un écran, vous devrez utiliser la mutation pairDevice. Et fournir le code d'appairage que vous obtenez de l'écran comme arguments dans le payload. Si l'exécution réussit, elle retournera les données demandées depuis le serveur, et un id sera attribué à l'écran. Cet id sera nécessaire à l'étape suivante pour renommer et assigner le contenu à l'écran.

```json
mutation {
  pairDevice(payload:{pairingCode:"3JRKC8"}){
          _id,
          deviceName,
          UUID,
          pairingCode,
          currentType,
          currentAssetId,
          localAppVersion
  }
}
```

![](https://support.optisigns.com/hc/article_attachments/43405542025235)

#### **2. Renommer l'écran appairé et assigner un asset/playlist à l'écran**

Pour modifier le nom de l'écran ou changer le contenu assigné à l'écran, vous pouvez utiliser la mutation updateDevice. Vous devrez fournir l'id de l'écran récupéré à l'étape précédente, et spécifier comment vous souhaitez modifier l'appareil dans le payload.

```json
mutation {
  updateDevice(_id:"6682d6d553fca60012953e17",payload: {deviceName: "GraphAPI Test",
    currentType: ASSET,
    currentAssetId: "uRQynMhDsJ6QY35Wf",
    orientation: LANDSCAPE}){
          _id,
          deviceName,
          UUID,
          pairingCode,
          currentType,
          currentAssetId,
          localAppVersion
  }
}
```

![](https://support.optisigns.com/hc/article_attachments/43405542028819)

Pour assigner une playlist à l'écran, c'est à peu près la même chose qu'assigner un asset à l'écran. Il suffit de changer le currentType en PLAYLIST, et de fournir l'id de la playlist.

```json
mutation {
  updateDevice(_id:"6126edf99834540019b30ff1",payload: {deviceName: "GraphAPI Test",
    currentType: PLAYLIST
    currentAssetId: "d87B9ARKPyH8YYBbs",
    orientation: LANDSCAPE}){
          _id,
          deviceName,
          UUID,
          pairingCode,
          currentType,
          currentAssetId,
          localAppVersion
  }
}
```

![](https://support.optisigns.com/hc/article_attachments/43405572471955)

**Article précédent - [Commencer](https://support.optisigns.com/hc/en-us/articles/4414563863827-Get-Started)**

**Article suivant - [Tutoriel : Créer, mettre à jour, ajouter, supprimer des éléments des playlists](https://support.optisigns.com/hc/en-us/articles/4414558295955-Tutorial-Create-Update-Add-Remove-items-from-Playlists)**
