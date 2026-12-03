"""Local, randomized pixel-cat animations using the original v0.3 GIF."""
import random
from PIL import Image, ImageTk, ImageSequence, ImageChops, ImageDraw, ImageOps

# Edit these values to personalize your cat.
MIN_PAUSE = 700
MAX_PAUSE = 3000

ACTION_WEIGHTS = {
    'run': 3,
    'nap': 2,
    'love': 4,
    'jump': 3,
    'spin': 2,
    'idle': 1,
}


def build_actions(gif_path):
    """Prepare all frames once; no AI, networking or heavy animation loop."""
    with Image.open(gif_path) as gif:
        original = [(f.convert('RGB'), f.info.get('duration', 80))
                    for f in ImageSequence.Iterator(gif)]
    first = original[0][0]
    width, height = first.size
    bg = first.getpixel((0, 0))
    # In the original I am LAZY v0.3 GIF, frame 0 has the cat on the
    # left and the ball far to the right. Isolate the cat only.
    left = first.crop((0, 0, width // 2, height))
    bounds = ImageChops.difference(left, Image.new('RGB', left.size, bg)).getbbox()
    if not bounds:
        raise ValueError('Could not locate cat in the original GIF')
    sprite = left.crop(bounds)
    x0, _, _, ground = bounds

    def scene(cat=sprite, lift=0, decorations=None):
        frame = Image.new('RGB', (width, height), bg)
        frame.paste(cat, (x0 + (sprite.width-cat.width)//2, ground-cat.height-lift))
        if decorations:
            decorations(ImageDraw.Draw(frame))
        return frame

    def heart(draw, x, y):
        pattern = ('0110110', '1111111', '1111111', '0111110',
                   '0011100', '0001000')
        for row, line in enumerate(pattern):
            for col, pixel in enumerate(line):
                if pixel == '1':
                    draw.point((x+col, y+row), fill='#F472B6')

    def love_frame(i):
        def deco(d):
            heart(d, x0+sprite.width+4, 13-i%6)
            if i >= 4:
                heart(d, x0+sprite.width+16, 18-i%7)
        return scene(decorations=deco)

    def nap_frame(i):
        curled = sprite.resize((sprite.width, max(1, sprite.height*2//3)), Image.Resampling.NEAREST)
        def deco(d):
            d.text((x0+sprite.width+3, 10-i%5), 'z', fill='#A3A3A3')
            if i%8 >= 3:
                d.text((x0+sprite.width+13, 3), 'Z', fill='#FACC15')
        return scene(curled, decorations=deco)

    def spin_frame(i):
        # A squash and flip makes a little pixel-art turnaround.
        base = ImageOps.mirror(sprite) if i in (2,3,4) else sprite
        widths = [1, .45, .7, 1, .7, .45, 1]
        return scene(base.resize((max(1, round(sprite.width*widths[i])), sprite.height), Image.Resampling.NEAREST))

    rest = scene()
    return {
        'run': original,
        'idle': [(rest, 900)],
        'jump': [(scene(lift=h), 90) for h in [0,3,6,9,7,4,1,0]*2],
        'nap': [(nap_frame(i), 220) for i in range(16)],
        'love': [(love_frame(i), 150) for i in range(14)],
        'spin': [(spin_frame(i), 100) for i in range(7)]*2,
    }, rest


def start_cat(root, label, gif_path):
    actions, rest = build_actions(gif_path)
    # Tk images must be created and displayed on the GUI thread.
    frames = {name: [(ImageTk.PhotoImage(im, master=label), delay)
                     for im, delay in seq] for name, seq in actions.items()}
    idle_image = ImageTk.PhotoImage(rest, master=label)
    last = None

    def choose_action():
        nonlocal last
        if not label.winfo_exists():
            return
        choices = [name for name in frames if name != last and ACTION_WEIGHTS.get(name, 0) > 0]
        if not choices:
            choices = ['idle']
        weights = [max(1, ACTION_WEIGHTS.get(name, 1)) for name in choices]
        last = random.choices(choices, weights=weights, k=1)[0]
        play(last, 0)

    def play(name, index):
        if not label.winfo_exists():
            return
        if index == len(frames[name]):
            label.configure(image=idle_image, text='')
            root.after(random.randint(MIN_PAUSE, MAX_PAUSE), choose_action)
            return
        photo, duration = frames[name][index]
        label.configure(image=photo, text='')
        root.after(max(25, int(duration)), play, name, index+1)

    choose_action()
