// Command rewriteterms applies terms_map.json: Task2/source → knowledge_base.
package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

type termsFile struct {
	Replacements map[string]string `json:"replacements"`
}

func main() {
	root := repoRoot()
	mapPath := flag.String("map", filepath.Join(root, "terms_map.json"), "path to terms_map.json")
	srcDir := flag.String("src", filepath.Join(root, "Task2", "source"), "source documents dir")
	dstDir := flag.String("dst", filepath.Join(root, "knowledge_base"), "output knowledge_base dir")
	flag.Parse()

	reps, err := loadReplacements(*mapPath)
	if err != nil {
		fail(err)
	}
	n, err := rewriteTree(*srcDir, *dstDir, reps)
	if err != nil {
		fail(err)
	}
	fmt.Printf("rewrote %d files → %s\n", n, *dstDir)
	if n < 30 {
		fmt.Fprintf(os.Stderr, "warning: expected ≥30 knowledge files\n")
		os.Exit(2)
	}
}

func repoRoot() string {
	// scripts/rewriteterms → repo root
	wd, err := os.Getwd()
	if err != nil {
		return "."
	}
	// allow run from module dir or repo root
	if filepath.Base(wd) == "rewriteterms" {
		return filepath.Clean(filepath.Join(wd, "..", ".."))
	}
	if _, err := os.Stat(filepath.Join(wd, "terms_map.json")); err == nil {
		return wd
	}
	return filepath.Clean(filepath.Join(wd, "..", ".."))
}

func loadReplacements(path string) (map[string]string, error) {
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("missing map %s: %w", path, err)
	}
	var tf termsFile

	if err = json.Unmarshal(raw, &tf); err != nil {
		return nil, err
	}
	if len(tf.Replacements) == 0 {
		// flat map fallback
		var flat map[string]any

		if err = json.Unmarshal(raw, &flat); err != nil {
			return nil, err
		}
		out := make(map[string]string, len(flat))
		for k, v := range flat {
			if strings.HasPrefix(k, "_") {
				continue
			}
			s, ok := v.(string)
			if !ok {
				continue
			}
			out[k] = s
		}
		if len(out) == 0 {
			return nil, fmt.Errorf("%s: empty replacements", path)
		}

		return out, nil
	}
	out := make(map[string]string, len(tf.Replacements))
	for k, v := range tf.Replacements {
		if strings.HasPrefix(k, "_") {
			continue
		}
		out[k] = v
	}

	return out, nil
}

func rewriteText(text string, replacements map[string]string) string {
	keys := make([]string, 0, len(replacements))
	for k := range replacements {
		keys = append(keys, k)
	}
	sort.Slice(keys, func(i, j int) bool { return len(keys[i]) > len(keys[j]) })
	for _, k := range keys {
		text = strings.ReplaceAll(text, k, replacements[k])
	}

	return text
}

func rewriteTree(srcDir, dstDir string, replacements map[string]string) (int, error) {
	st, err := os.Stat(srcDir)
	if err != nil || !st.IsDir() {
		return 0, fmt.Errorf("missing source dir: %s", srcDir)
	}
	if err = os.MkdirAll(dstDir, 0o755); err != nil {
		return 0, err
	}

	count := 0
	err = filepath.WalkDir(srcDir, func(path string, d os.DirEntry, walkErr error) error {
		if walkErr != nil {
			return walkErr
		}

		if d.IsDir() {
			return nil
		}
		ext := strings.ToLower(filepath.Ext(path))

		if ext != ".md" && ext != ".txt" && ext != ".jsonl" {
			return nil
		}
		rel, err := filepath.Rel(srcDir, path)

		if err != nil {
			return err
		}
		raw, err := os.ReadFile(path)

		if err != nil {
			return err
		}
		outPath := filepath.Join(dstDir, rel)

		if err := os.MkdirAll(filepath.Dir(outPath), 0o755); err != nil {
			return err
		}
		out := rewriteText(string(raw), replacements)

		if err := os.WriteFile(outPath, []byte(out), 0o644); err != nil {
			return err
		}
		count++

		return nil
	})

	return count, err
}

func fail(err error) {
	fmt.Fprintln(os.Stderr, err)
	os.Exit(1)
}
