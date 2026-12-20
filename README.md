# origami
Origami patterns I've developed (with links to other patterns). All pictures are of things I have folded with notes in a readme if it wasn't of my design. Octopus is probably the place to start with something simple. Shells is has some reasonably simple folds but few instructions. Shells and Spirals both have Python scripts to generate different forms. Spirals generate patterns from Tomoko Fuse's Spirals book.

## Local pattern generation

[CreaseGen](creasegen/README.md) generates curves (similar to Ekaterina Lukasheva's Curved Origami book), tilings (as seen in Robert Lang's Twists, Tilings, and Tessellation, and
some ideas about Yoshimura + sine patterns. These curves are generated from text-based TOML files, with SVG output for Cricut and Origami Simulator.

CreaseGen also includes [Fuse whirlpools and ammonites](creasegen/README.md#fuse-whirlpools-and-ammonites),
including the ammonite spacing adjustment and original shaped cut outlines.

```powershell
cd creasegen
python creasegen.py patterns/katetess/pretty22.toml --preview
```

# Additional resources

## Curved Folds
If you don't know about curved folding, well, it is my favorite. 

I recommend [Curved Folding Origami Design by Jun Mitani](https://www.amazon.com/Curved-Folding-Origami-Design-Jun-Mitani/dp/0367180251/) and [his website](http://mitani.cs.tsukuba.ac.jp/en/).

I also recommend [Curved Origami: Unlocking the Secrets of Curved Folding in Easy Steps](https://www.amazon.com/Curved-Origami-Unlocking-Secrets-Folding/dp/0997311991)by Ekaterina Lukasheva. Note that the [LukashevaCurved](LukashevaCurved) is based on the information in her book about creating curved create tesselations. 

If you don't know about [Amanda Ghassaei's Origami Simulator](http://www.amandaghassaei.com/projects/origami_simulator/), it is amusing and has neat crease and cut patterns in the examples.

## Precreasing
I did some precreasing by hand. Then I wanted a laser cutter after talking to [origami expert Robert Lang on our podcast](https://embedded.fm/episodes/313). I ended up with a [Cricut Maker](https://cricut.com/en_us/cricut-maker) at 1/10th the price. It isn't perfect for this but it is a lot more fun than doing it by hand.

(I don't know how to share projects in Cricut's Design Space but if you know and want the project, let me know and we can figure it out.)

## Other Favorite Books

* [Tessalations for Everyone by Ilan Garibi](https://www.amazon.com/Origami-Tessellations-Everyone-Original-Designs/dp/9659270003/). Tesselations are meditative and the results are very pretty. This book makes the imposssibly complicated a step-by-step process and gives the grounding to let you try out your own ideas.

* [Spirals by Tomoko Fuse](https://viereck-verlag.de/en/produkt/spiral-origami-art-design/). The shells I've designed owe a lot to Fuse's spirals. The [spirals](spirals) directory is devoted to generating the patterns from her book. The [FuseSpirals](FuseSpirals) directory is based on the information in her book about creating ammonite shells and whirlpools.

* [Origami Design Secrets by Robert Lang](https://www.amazon.com/Origami-Design-Secrets-Mathematical-Methods/dp/1568814364/): A weighty tome with a wealth of detail. It took me a year to get through but was worth it. The text makes sense and makes it easier to look at origami directions to see the results (and how to make designs better).


