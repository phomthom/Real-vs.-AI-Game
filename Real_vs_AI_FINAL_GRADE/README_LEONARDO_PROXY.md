# Real vs AI — Leonardo Local Proxy Version

This version fixes the browser `Failed to fetch` issue by avoiding direct browser calls to Leonardo AI.

## How to run

1. Unzip this folder.
2. Double-click:

```text
start_leonardo_game.bat
```

3. The game opens at:

```text
http://127.0.0.1:8790/
```

4. Upload photos and generate AI twins.

Keep the command window open while playing.


## If you see "ModuleNotFoundError: No module named requests"

Use the updated launcher:

```text
start_leonardo_game.bat
```

This version runs:

```text
python -m pip install --user flask flask-cors pillow requests
```

That installs packages into the same Python that starts the server.

If it still fails, try:

```text
start_leonardo_game_py_launcher.bat
```



## Fix included in this version

This version fixes Leonardo API request parameters:

```text
init_image_id
init_strength
isInitImage
```

The earlier version used `initImageId`, which Leonardo rejects with:

```text
Unexpected variable initImageId
```


## API schema fix in this version

This package removes the invalid `isInitImage` field.

The Leonardo generation request now uses only documented fields for image-to-image:

```text
init_image_id
init_strength
width
height
num_images
guidance_scale
scheduler
alchemy
presetStyle
public
```

If Leonardo rejects a request again, the error popup will also show the exact payload keys sent.
