import torch
import pandas as pd

class NameGen:
    def __init__(self):
        self.characters = None
        self.char_to_ind = None
        self.ind_to_char = None
        self.ngrams = None
        # Defining the NameGen class with initialization of attributes

    def train(self, words, N=4):
        # Load dataset and train the model

        self.characters = sorted(list(set(''.join(words))))
        #print(f"Vocab Tokens:\n {self.characters}")
        # Create vocabulary - get and sort unique characters in the dataset (basically alphabet)
        
        vocab_len = len(self.characters) + 1
        #print(f"Vocab Length: {vocab_len}")
        # Calculate the vocabulary length (characters) + 1 (for the dot) and print it
        
        self.char_to_ind = {}
        for i, s in enumerate(self.characters):
            self.char_to_ind[s] = i +  1
        # Create character-to-index mapping (key-value pairs)
        
        self.char_to_ind['.'] = 0
        # The dot represents marker for the start and end of a name
        
        #print(f"Character-to-Index mapping:\n {self.char_to_ind}")
        # Print the mapping to showcase how it works
        
        self.ind_to_char = {}
        for s, i in self.char_to_ind.items():
            self.ind_to_char[i] = s
        # Create index-to-character mapping (key-value pairs), basically the reverse of char_to_ind
        
        self.ngrams = torch.zeros(tuple([vocab_len]*N), dtype=torch.int32)
        # Initialize a tensor to store frequency of four characters occurring together
        # Size of each axis is dynamic and based on the vocab length
        # dtype=torch.int32 means that the tensor will store integers using 32 bits per element
        
        # Implementation of torch.zeros without pyTorch:
        # self.ngrams = [[[[0 for _ in range(vocab_len)] for _ in range(vocab_len)] for _ in range(vocab_len)] for _ in range(vocab_len)]
        
        #print("Training starts ...")
        for word in words:
            chs = ['.']*(N-1) + list(word) + ['.']*(N-1)
            # Add padding dots to the word
            # Three dots (sentinel characters) act as markers indicating the start and end of a name
            
            for c in range(len(chs)-N+1):
                ixs = []
                for i in range(N):
                    ixs.append(self.char_to_ind[chs[c+i]])
                
                self.ngrams[tuple(ixs)] += 1
            
            # for ch1, ch2, ch3, ch4 in zip(chs, chs[1:], chs[2:], chs[3:]):
            #     ix1 = self.char_to_ind[ch1]
            #     ix2 = self.char_to_ind[ch2]
            #     ix3 = self.char_to_ind[ch3]
            #     ix4 = self.char_to_ind[ch4]
            #     self.ngrams[ix1, ix2, ix3, ix4] += 1

            # Populate the ngrams tensor with frequencies
            # self.ngrams[1][2][3][4] would contain the frequency of occurrence of the 'abcd' sequence
        
        #print("Training finished!")
        

    def save(self, path="namegen_weights.pt"):
        torch.save(self.ngrams, "namegen_weights.pt")
        #Save the trained model weights

    def generate_names(self, N=4, num_names=1):
        # Passing the number of words to generate
        output = []

        for _ in range(num_names):
            name = []
            # Empty list for a name, since every element would be generated
            ixs = [0]*(N-1)
            # ix1 = ix2 = ix3 = 0

            # Initialize indices for generating names
            
            while True:
                p = self.ngrams[tuple(ixs)].float()
                p = p / p.sum()
                # Calculate probabilities of the next character and normalize them

                probs_flat = p.view(-1)
                # Collapse all dimensions into a single dimension
                
                adjusted_ix = torch.multinomial(probs_flat, num_samples=1)
                # Randomly sample the next character index based on the input probabilities provided

                out = self.ind_to_char[adjusted_ix.item()]
                # Use ind_to_char to take sample a character (letter) by its index
                
                name.append(out)
                # Append the sampled character to the name

                ixs.pop(0)
                ixs.append(adjusted_ix)
                
                # ix1 = ix2
                # ix2 = ix3
                # ix3 = adjusted_ix
                # Update indices for next iteration
                
                if adjusted_ix == 0:
                    break
                # If the sampled character is a dot - stop

            name = ''.join(name[:-1])
            # Remove the last character from the name list (the dot) and concatenate the remaining characters into string
            
            name_capitalized = name[0].upper() + name[1:]
            output.append(name_capitalized)
            #print(name_capitalized)
            # Capitalize the first letter of the generated name and print it

        return output
    

# Usage
if __name__ == "__main__":

    COUNTRY_CODES = ["JP"]

    df = pd.read_csv("archive/names.csv")

    def get_places_by_country_code(lst_of_country_codes):
        temp_df = df.loc[df['country code'].isin(lst_of_country_codes)]
        return list(temp_df['asciiname'].dropna())

    def get_all_places():
        return list(df['asciiname'].dropna())

    def get_places_by_feature_class(lst_of_classes):
        temp_df = df.loc[df['feature class'].isin(lst_of_classes)]
        return list(temp_df['asciiname'].dropna())

    model = NameGen()
    model.train(get_places_by_feature_class(COUNTRY_CODES), N=4)

    #model.save()

    #model.train(get_all_cities(), N=n)
    out = model.generate_names(num_names=10, N=4)
    for o in out:
        print(o, end= ", ")
    print("")
